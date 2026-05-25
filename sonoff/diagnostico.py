import requests
import json

def check_sonoff_api(ip):
    url = f"http://{ip}:8081/zeroconf/info"
    payload = {"deviceid": "", "data": {}}
    try:
        print(f"[*] Testando IP: {ip}...")
        # Timeout curto para não travar
        response = requests.post(url, json=payload, timeout=2)
        if response.status_code == 200:
            print(f"[!] ACHOU! Sonoff respondendo em {ip}")
            print(f"Resposta: {response.text}")
            return True
    except Exception:
        pass
    return False

ips_para_testar = ["192.168.1.14", "192.168.1.15", "192.168.1.3", "192.168.1.5"]

if __name__ == "__main__":
    found_any = False
    for ip in ips_para_testar:
        if check_sonoff_api(ip):
            found_any = True
    
    if not found_any:
        print("\n[?] Nenhum IP respondeu na porta 8081.")
        print("Dica: Se o LED pisca 2x e para, ele cria um AP Wi-Fi chamado 'ITEAD-XXXXXXXX'.")
        print("Você já configurou o Wi-Fi dele via 10.10.7.1?")
