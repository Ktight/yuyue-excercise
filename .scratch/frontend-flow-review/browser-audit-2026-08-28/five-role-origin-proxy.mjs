import http from 'node:http'

const upstream = { hostname:'127.0.0.1', port:8080 }
const ports = [8091,8092,8093,8094,8095]
const hopByHop = new Set(['connection','keep-alive','proxy-authenticate','proxy-authorization','te','trailers','transfer-encoding','upgrade'])

function filtered(headers) {
  return Object.fromEntries(Object.entries(headers).filter(([name])=>!hopByHop.has(name.toLowerCase())))
}

for (const port of ports) {
  http.createServer((request,response)=>{
    const headers=filtered(request.headers)
    headers.host='127.0.0.1:8090'
    const proxy=http.request({...upstream,method:request.method,path:request.url,headers},upstreamResponse=>{
      const responseHeaders=filtered(upstreamResponse.headers)
      response.writeHead(upstreamResponse.statusCode??502,responseHeaders)
      upstreamResponse.pipe(response)
    })
    proxy.on('error',()=>{
      if(!response.headersSent)response.writeHead(502,{'content-type':'text/plain; charset=utf-8'})
      response.end('Local preview proxy unavailable')
    })
    request.pipe(proxy)
  }).listen(port,'127.0.0.1')
}

process.on('SIGTERM',()=>process.exit(0))
