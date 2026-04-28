import subprocess
import json

def get_interfaces_data():
    """Взема мрежови интерфейси и IP адреси чрез PowerShell."""
    ips_map = {}
    interface_list = []
    
    try:
        # Имена и индекси
        cmd_net = 'powershell "Get-NetAdapter | Select-Object Name, ifIndex | ConvertTo-Json"'
        res_net = subprocess.run(cmd_net, capture_output=True, text=True, shell=True)
        
        # IP адреси
        cmd_ip = 'powershell "Get-NetIPAddress -AddressFamily IPv4 | Select-Object InterfaceIndex, IPAddress | ConvertTo-Json"'
        res_ip = subprocess.run(cmd_ip, capture_output=True, text=True, shell=True)

        if res_ip.returncode == 0:
            ip_data = json.loads(res_ip.stdout)
            if isinstance(ip_data, dict): ip_data = [ip_data]
            for item in ip_data:
                idx = item.get("InterfaceIndex")
                if idx is not None:
                    ips_map[idx] = item.get("IPAddress")

        if res_net.returncode == 0:
            net_data = json.loads(res_net.stdout)
            if isinstance(net_data, dict): net_data = [net_data]
            for item in net_data:
                interface_list.append({
                    "Name": item.get("Name", "Unknown"),
                    "ifIndex": item.get("ifIndex", 0)
                })
    except Exception:
        pass
        
    return ips_map, interface_list
