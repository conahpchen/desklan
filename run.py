import lab,threading,uvicorn
if __name__=='__main__':
    lab.setup()
    service=lab.serve()
    threading.Thread(target=service.serve_forever,daemon=True).start()
    try:uvicorn.run('server:app',host='127.0.0.1',port=18741,proxy_headers=False)
    finally:service.shutdown();service.server_close()
