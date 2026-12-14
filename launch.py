import webbrowser,threading,time,runpy,lab
def launch():
    for _ in range(60):
        try:
            if lab.call('/sessions','user',port=18741)[0]==200:
                webbrowser.open('http://127.0.0.1:18741/')
                return
        except (ValueError,OSError):
            pass
        time.sleep(.25)
if __name__=='__main__':
    threading.Thread(target=launch,daemon=True).start()
    runpy.run_path('run.py',run_name='__main__')
