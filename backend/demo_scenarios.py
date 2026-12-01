"""Ba kịch bản: 1=Read-Your-Writes, 2=Monotonic Reads, 3=Failover."""
from .transport import tcp_rpc


def run_demo(number, proxy, cluster):
    if cluster is None:
        raise ValueError('Demo chỉ dùng trong chế độ local mock; không thay đổi dữ liệu cluster nhóm.')
    proxy.reset_session()
    cluster.reset()
    if number==1:
        cluster.toggle_lag(1)
        proxy.put('username','Thai_ReadYourWrites')
        return proxy.get('username')
    if number==2:
        proxy.put('mon_key','Gia_Tri_v1')
        cluster.toggle_lag(2)
        # Another client's write; do not advance THIS proxy's V_write.
        tcp_rpc(cluster.primary_addr,{'action':'PUT','key':'mon_key','value':'Gia_Tri_Moi_v2'},proxy.timeout)
        proxy.preferred_replica=1
        proxy.get('mon_key')
        proxy.preferred_replica=2
        return proxy.get('mon_key')
    if number==3:
        proxy.put('fail_key','Du_Lieu_An_Toan')
        cluster.toggle_alive(1)
        return proxy.get('fail_key')
    raise ValueError('Demo không hợp lệ.')
