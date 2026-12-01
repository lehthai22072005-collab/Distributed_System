"""Regression tests run unchanged on Windows and Linux with real TCP sockets."""
import sys,unittest,json,threading,urllib.request,urllib.error,urllib.parse,time,socketserver,ast
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from backend.proxy import SmartClientProxy
from backend.web import create_http_server
from backend.transport import tcp_rpc
from backend.mock_cluster import MockStorageCluster
from backend.demo_scenarios import run_demo
class Fixes(unittest.TestCase):
 def setUp(self):
  self.cluster=MockStorageCluster(0,(0,0));self.addCleanup(self.cluster.close)
  self.proxy=SmartClientProxy(self.cluster.primary_addr,self.cluster.replica_addrs,timeout=.2)
  self.server=create_http_server(self.proxy,None,port=0);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.addCleanup(lambda:(self.server.shutdown(),self.server.server_close(),self.thread.join(2)))
  self.url='http://%s:%s'%self.server.server_address
 def post(self,path,params):
  try:r=urllib.request.urlopen(urllib.request.Request(self.url+path+'?'+urllib.parse.urlencode(params),method='POST'))
  except urllib.error.HTTPError as exc:r=exc
  with r:return r.status,json.load(r)
 def addresses(self):return {k:'%s:%s'%a for k,a in zip(['p','r1','r2'],[self.proxy.primary_addr,self.proxy.replica_addrs[1],self.proxy.replica_addrs[2]])}
 def test_mutable_put_cache(self):
  value={'name':'An','nested':{'items':[1]}};self.proxy.enable_cache=True;self.proxy.put('x',value);value['name']='CHUA_GHI';value['nested']['items'].append(2)
  cached=self.proxy.get('x');actual=tcp_rpc(self.proxy.primary_addr,dict(action='GET',key='x'));self.assertEqual(cached['value'],actual['value']);self.assertEqual(cached['value']['nested']['items'],[1])
 def test_copy_before_network(self):
  value={'name':'An'};original=self.proxy._socket_rpc
  def changed(*args,**kwargs):
   value['name']='CHUA_GHI';return original(*args,**kwargs)
  self.proxy._socket_rpc=changed;self.proxy.enable_cache=True;self.proxy.put('x',value);self.assertEqual(self.proxy.get('x')['value'],{'name':'An'})
 def test_same_config_preserves_session(self):
  p=self.proxy;p.put('x','v1');self.cluster.toggle_lag(1);p.put('x','v2');self.assertEqual(p.get('x')['value'],'v2');p.enable_cache=True;before=p.snapshot()
  status,result=self.post('/api/net_config',self.addresses());self.assertEqual(status,200);self.assertFalse(result['session_reset']);self.assertEqual(p.snapshot(),before)
  p.enable_cache=False;self.assertEqual(p.get('x')['value'],'v2')
 def test_changed_config_new_session(self):
  p=self.proxy;p.put('x','v');p.get('x');p.enable_cache=True;addresses=self.addresses();addresses['r1'],addresses['r2']=addresses['r2'],addresses['r1'];status,result=self.post('/api/net_config',addresses)
  self.assertEqual(status,200);self.assertTrue(result['session_reset']);self.assertEqual(p.read_versions,{});self.assertEqual(p.local_cache,{});self.assertEqual(p.replica_addrs[1],self.cluster.replica_addrs[2])
 def test_invalid_config_is_atomic(self):
  self.proxy.put('x','v');before=self.proxy.snapshot();data=self.addresses();data['r1']='bad:abc';status,result=self.post('/api/net_config',data);self.assertEqual(status,400);self.assertEqual(self.proxy.snapshot(),before)
 def test_demo_ryw(self):
  r=run_demo(1,self.proxy,self.cluster);self.assertEqual(r['source'],'Replica 2');self.assertGreater(self.proxy.metrics['ryw_violations_blocked'],0)
 def test_demo_mr(self):
  r=run_demo(2,self.proxy,self.cluster);self.assertEqual(r['source'],'Replica 1');self.assertGreater(self.proxy.metrics['monotonic_violations_blocked'],0);self.assertEqual(self.proxy.metrics['ryw_violations_blocked'],0)
 def test_demo_failover(self):
  r=run_demo(3,self.proxy,self.cluster);self.assertEqual(r['source'],'Replica 2');self.assertEqual(self.proxy.metrics['failover_events'],1)
 def test_cache_delete(self):
  p=self.proxy;p.enable_cache=True;p.put('x',{'items':[1]});r=p.get('x');r['value']['items'].append(2);self.assertEqual(p.get('x')['value'],{'items':[1]});p.delete('x');self.assertEqual(p.get('x')['status'],'NOT_FOUND')
 def test_unicode_large(self):
  v='Tiếng Việt 😀 '*6000;self.proxy.put('large',v);self.assertEqual(self.proxy.get('large')['value'],v)
 def test_real_timeout(self):
  class Handler(socketserver.BaseRequestHandler):
   def handle(self):time.sleep(.7)
  class Server(socketserver.ThreadingTCPServer):daemon_threads=True
  server=Server(('127.0.0.1',0),Handler);t=threading.Thread(target=server.serve_forever,daemon=True);t.start();self.addCleanup(lambda:(server.shutdown(),server.server_close(),t.join(2)))
  p=self.proxy;p.put('x','v');p.replica_addrs[1]=server.server_address;start=time.monotonic();self.assertEqual(p.get('x')['source'],'Replica 2');self.assertLess(time.monotonic()-start,3)
 def test_http_ui(self):
  with urllib.request.urlopen(self.url) as r:self.assertEqual(r.read().decode(),(R/'frontend/index.html').read_text(encoding='utf-8'))
  self.assertEqual(self.post('/api/get',{})[0],400);self.assertEqual(self.post('/api/oops',{})[0],404)
if __name__=='__main__':unittest.main(verbosity=2)
