"""Fixed endpoints. Alternative credentials live only in the desktop bridge."""
import json
from http.client import HTTPSConnection

SERVICES={
    'openai':('api.openai.com','/v1/chat/completions',''),
    'gemini':('generativelanguage.googleapis.com','/v1beta/openai/chat/completions',''),
    'minimax':('api.minimax.cn','/v1/chat/completions','MiniMax-M4'),
    'silicon':('api.siliconflow.cn','/v1/chat/completions',''),
    'qianfan':('qianfan.baidubce.com','/v2/chat/completions','deepseek-v4.1-flash'),
    'tencent':('tokenhub.tencentmaas.com','/v1/chat/completions',''),
    'spark':('spark-api-open.xf-yun.com','/v1/chat/completions','generalv3.5'),
    'qwen':('dashscope.aliyuncs.com','/compatible-mode/v1/chat/completions','qwen-plus'),
    'glm':('open.bigmodel.cn','/api/paas/v4/chat/completions','glm-4.7-flash'),
}


def send(bridge, provider, message, limit):
    if provider not in SERVICES:raise ValueError('请选择支持的服务')
    key=getattr(bridge,'_keys46',{}).get(provider)
    if not key:raise ValueError('请先在 AI 设置中填写该厂商的 API Key')
    host,path,model=SERVICES[provider]
    model=getattr(bridge,'_models47',{}).get(provider) or model
    if not model:raise ValueError('请填写控制台中已开通的模型 ID')
    options={'qwen':{'enable_thinking':False},'glm':{'thinking':{'type':'disabled'}}}.get(provider,{})
    options['max_completion_tokens' if provider=='openai' else 'max_tokens']=limit
    body=json.dumps(dict(model=model,messages=[dict(role='user',content=message)],stream=False,**options)).encode()
    conn=HTTPSConnection(host,timeout=85)
    try:
        conn.request('POST',path,body,{'Authorization':'Bearer '+key,'Content-Type':'application/json'})
        response=conn.getresponse()
        if response.status!=200:raise ValueError('请求失败 HTTP '+str(response.status))
        return json.loads(response.read(500000))
    finally:conn.close()
