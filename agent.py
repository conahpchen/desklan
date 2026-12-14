import lab,time,threading,platform,sys
def api(path,data=None):
    status,out=lab.call(path,'agent',data,18741)
    if status!=200:raise RuntimeError(str(out))
    return out
def observe(task,confirm):
    start=time.monotonic()
    def sample(phase):
        row=lab.probe()
        if task.get('restricted'):row['code']=lab.call('/restricted')[1]['code']
        return dict(phase=phase,ms=int(1000*(time.monotonic()-start)),**row)
    rows=[sample('before')]
    stop=threading.Event()
    def listen():
        while not stop.wait(.4):
            if len(rows)>=75:break
            rows.append(sample('during'))
    rows.append(sample('during'))
    t=threading.Thread(target=listen,daemon=True)
    t.start()
    try:ok=confirm()
    finally:stop.set();t.join()
    rows.append(sample('after'))
    return dict(ticket=task['ticket'],os=platform.system(),rows=rows,confirmed=ok and time.monotonic()-start<60)
def confirm():
    msg='请复现本地测试应用提交。可在另一终端运行 python lab.py test ，然后确认。60 秒内有效。'
    if platform.system()=='Windows':
        import ctypes
        return ctypes.windll.user32.MessageBoxW(0,msg,'Desk Lab',1)==1
    return input(msg+' 输入 y 确认 > ').strip()=='y'
if __name__=='__main__':
    sid=int(sys.argv[1])
    while True:
        try:
            task=api(f'/agent/{sid}')
            if task.get('ticket'):
                data=observe(task,confirm)
                for i in range(3):
                    try:print(api(f'/agent/{sid}',data));break
                    except OSError:time.sleep(2**i)
                break
            if '--watch' not in sys.argv:print(task);break
        except OSError as e:
            if '--watch' not in sys.argv:raise
        time.sleep(2)
