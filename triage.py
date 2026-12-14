"""Read-only triage for engineer reports. Never grants a collection or write capability."""
import re
import time
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Note = Annotated[str, Field(min_length=1, max_length=180)]
Identifier = Annotated[str, Field(pattern=r'^[A-Za-z0-9_.:-]{1,80}$')]


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class Context(Strict):
    subject: Identifier | Literal[''] = ''
    request_id: Identifier | Literal[''] = ''
    checks_done: list[Note] = Field(default_factory=list, max_length=20)
    confirmed: list[Note] = Field(default_factory=list, max_length=20)
    engineer_hint: str = Field(default='', max_length=180)


class Amend(Context):
    rev: int


class Event(Strict):
    user: Identifier
    rid: Identifier
    reason: Literal['RULE_BLOCK', 'FORWARD', 'ROLE_REQUIRED', 'LOCAL_POLICY_DENY']


class Source(Strict):
    status: Literal['OK', 'ACCESS_DENIED', 'TIMEOUT', 'NOT_ENABLED', 'DATA_LOST', 'PARTIAL']
    events: list[Event] = Field(default_factory=list, max_length=100)

    @model_validator(mode='after')
    def consistent(self):
        if self.status == 'OK' and 'events' not in self.model_fields_set:
            raise ValueError('Completed query must include an explicit event list')
        if self.status != 'OK' and self.events:
            raise ValueError('Incomplete sources cannot supply conclusive records')
        return self


class Import(Strict):
    rev: int
    gateway: Source | None = None
    oa: Source | None = None
    endpoint: Source | None = None

    @model_validator(mode='after')
    def validate_sources(self):
        allowed = {'gateway': {'RULE_BLOCK', 'FORWARD'}, 'oa': {'ROLE_REQUIRED'},
                   'endpoint': {'LOCAL_POLICY_DENY'}}
        if not ((self.gateway and self.oa and not self.endpoint)
                or (self.endpoint and not self.gateway and not self.oa)):
            raise ValueError('Supply both backend sources or only the endpoint')
        for key, reasons in allowed.items():
            src = getattr(self, key)
            if src and any(row.reason not in reasons for row in src.events):
                raise ValueError('Unexpected event type for ' + key)
        return self


def redact(value):
    value = re.sub(r'(?i)\b(?:authorization|cookie)\s*[:=：][^\n，。]*', '[已隐藏]', value)
    return re.sub(r'(?i)(?:password|token|secret|api[_-]?key|密码|密钥)\s*[:=：]\s*\S+|'
                  r'[\w.+-]+@[\w.-]+|\bBearer\s+\S+|\bsk-[\w-]{8,}', '[已隐藏]', value.strip())


def context(data, role):
    return dict(subject=data.subject, request_id=data.request_id,
                checks_done=[redact(v) for v in data.checks_done],
                confirmed=[redact(v) for v in data.confirmed] if role == 'tech' else [],
                engineer_hint=redact(data.engineer_hint) if role == 'tech' else '',
                origin=role)


def signals(s):
    c = s['context']
    desc = s['description']
    fact = ' '.join([desc, s['feature'], s['code'], *c['confirmed']])
    checks = list(c['checks_done'])
    for pattern, label in [(r'已.{0,6}清.{0,3}缓存', '清缓存'), (r'已.{0,15}重启', '重启')]:
        if re.search(pattern, fact) and not any(label in item for item in checks):
            checks.append(label)
    guess = re.search(r'(?:怀疑|初判|可能是)([^，。；\n]+)', desc)
    # Do not use a negated symptom or an initial suspicion as a confirmed response code.
    symptoms = re.sub(r'(?:怀疑|初判|可能是)[^，。；\n]+', '', fact)
    symptoms = re.sub(r'(?:不是|没有|并非|未出现|未返回|未收到)\s*(?:HTTP\s*)?(?:403|超时)', '', symptoms, flags=re.I)
    error = bool(re.search(r'(?<!\d)403(?!\d)', symptoms))
    timeout = '超时' in symptoms
    return dict(
        service='OA' if re.search(r'(?i)(?<![a-z])oa(?![a-z])', s['product']+' '+fact) else 'other',
        symptom='mixed' if error and timeout else '403' if error else 'timeout' if timeout else 'unspecified',
        browsers=[x for x in ('Chrome', 'Edge', 'Firefox') if x.lower() in fact.lower()],
        scope='多人' if re.search('多人|同事也|其他人也', fact) else
              '疑似单人' if re.search('同事正常|其他用户正常', fact) else '待确认',
        checks_done=checks,
        checks_ineffective=bool(checks and re.search('无效|未解决|无改善|依然存在', fact+' '.join(checks))),
        hint=c['engineer_hint'] or (guess.group(1)[:100] if guess else ''),
        proxy_change='代理' in fact and '变更' in fact)


def start(s):
    sig = signals(s)
    s['signals'] = sig
    s['refs'] = []
    s['phase_start'] = len(s['evidence'])
    s.pop('finding', None)
    s['state'] = 'investigate'
    if sig['service']=='OA' and sig['symptom']=='403' and sig['scope']=='多人':
        s.update(route='shared', next_step='多人访问被拒，先核查公共网关策略及近期授权变更。',
                 hypotheses=['共享网关策略', '集中授权变更'])
    elif sig['service'] != 'OA':
        s.update(route='manual', next_step='请工程师确认应用及可用诊断能力，暂不领取通用探针。',
                 hypotheses=['应用状态', '服务依赖', '访问范围'])
    elif sig['symptom'] == '403':
        hypotheses = ['OA 角色权限', '网关访问策略', '终端策略']
        if re.search('DLP|终端', sig['hint'], re.I):
            hypotheses.insert(0, hypotheses.pop())
        s['hypotheses'] = hypotheses
        if not s['context']['subject'] or not s['context']['request_id']:
            s.update(route='identify', next_step='补充用户代号和本次请求编号，再关联 OA 与网关记录。')
        else:
            s.update(route='backend', next_step='请导入本次请求的网关与 OA 查询结果。')
    elif sig['symptom'] == 'timeout':
        shared = sig['scope'] == '多人' or sig['proxy_change']
        s.update(route='shared' if shared else 'connectivity',
                 hypotheses=['公共代理变更', 'OA 可用性'] if shared else ['单机网络路径', 'OA 可用性'],
                 next_step='优先核查代理变更时间和公共服务可用性。' if shared else '先确认同事的访问结果及失败时间。')
    else:
        s.update(route='clarify', hypotheses=['请求链路', '访问策略'],
                 next_step='请补充本次请求的具体响应码或超时现象，区分不同请求。')


def assess(s, batch):
    ctx = s['context']
    for key in ('gateway', 'oa', 'endpoint'):
        source = getattr(batch, key)
        if source is None:
            continue
        matches = [r.reason for r in source.events if r.user == ctx['subject'] and r.rid == ctx['request_id']]
        status = source.status if source.status != 'OK' else ('MATCH' if matches else 'NO_MATCH')
        s['evidence'].append(dict(id=len(s['evidence'])+1, at=time.time(), source=key,
                                  status=status, reasons=sorted(set(matches)),
                                  excluded=len(source.events)-len(matches), origin='tech_import',
                                  subject=ctx['subject'], request_id=ctx['request_id']))
    ev = s['evidence'][s['phase_start']:]
    s['refs'] = [e['id'] for e in ev]
    codes = {r for e in ev for r in e['reasons']}
    if any(e['status'] not in ('MATCH','NO_MATCH') for e in ev):
        route, text = 'unavailable', '证据不可用或不完整，请核对读取权限和采集范围。'
    elif ('RULE_BLOCK' in codes and len(codes)>1) or ('LOCAL_POLICY_DENY' in codes and len(codes)>1):
        route, text = 'conflict', '同一请求的证据冲突，请核对时间、转发关系和请求编号。'
    elif 'RULE_BLOCK' in codes:
        route, text = 'gateway', '记录指向网关拒绝，请复核该规则的适用范围。'
    elif codes == {'FORWARD', 'ROLE_REQUIRED'}:
        route, text = 'role', '网关已转发，OA 报告缺少角色，请核对授权变更。'
    elif 'LOCAL_POLICY_DENY' in codes:
        route, text = 'local', '终端记录显示本地策略拒绝，请确认策略是否符合预期。'
    elif not codes and not batch.endpoint:
        route, text = 'ask_endpoint', '两侧均无匹配记录，请工程师决定是否补充终端证据。'
    else:
        route, text = 'inconclusive', '证据不足，保留未定，请核实记录完整性。'
    s.update(route=route, next_step=text, state='investigate' if route=='ask_endpoint' else 'human')
