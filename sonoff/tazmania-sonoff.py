import socket
import hashlib
import time
import requests
import os
import argparse
import threading
from zeroconf import Zeroconf, ServiceBrowser
from server.ota_server import start_server

PORT = 8000

def get_local_ip():
    """Retorna o IP local da máquina."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip

def calculate_sha256(file_path):
    """Calcula o SHA256 de um arquivo."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()

def is_tasmota(ip):
    """Verifica se um IP responde como um dispositivo Tasmota."""
    try:
        # O Tasmota responde ao comando Status via HTTP
        response = requests.get(f"http://{ip}/cm?cmnd=Status", timeout=2)
        if response.status_code == 200 and "Status" in response.text:
            return True
    except:
        pass
    return False

def discover_devices(timeout=5):
    """Procura dispositivos Sonoff DIY e Tasmota na rede via mDNS e validação HTTP."""
    devices = []
    
    class UnifiedListener:
        def remove_service(self, zeroconf, type, name):
            pass

        def add_service(self, zeroconf, type, name):
            info = zeroconf.get_service_info(type, name)
            if info:
                ip = socket.inet_ntoa(info.addresses[0])
                if "_ewelink._tcp.local." in type:
                    device_id = name.split(".")[0].replace("eWeLink_", "")
                    devices.append({
                        "id": device_id, 
                        "ip": ip, 
                        "name": name, 
                        "type": "Sonoff DIY",
                        "port": 8081
                    })
                elif "_http._tcp.local." in type:
                    # Se for HTTP, verificamos se é um Tasmota real
                    if is_tasmota(ip):
                        devices.append({
                            "id": name.split(".")[0], 
                            "ip": ip, 
                            "name": name, 
                            "type": "Tasmota",
                            "port": 80
                        })

        def update_service(self, zeroconf, type, name):
            pass

    zeroconf = Zeroconf()
    listener = UnifiedListener()
    
    browser_sonoff = ServiceBrowser(zeroconf, "_ewelink._tcp.local.", listener)
    browser_tasmota = ServiceBrowser(zeroconf, "_http._tcp.local.", listener)
    
    print(f"[*] Buscando dispositivos por {timeout} segundos...")
    time.sleep(timeout)
    zeroconf.close()
    
    # Se o IP conhecido 192.168.1.17 não apareceu via mDNS, tentamos validá-lo manualmente
    # Isso ajuda caso o mDNS do dispositivo esteja travado ou desativado
    known_ips = ["192.168.1.17"] # Podemos expandir essa lista ou ler de um histórico
    for ip in known_ips:
        if not any(d['ip'] == ip for d in devices):
            if is_tasmota(ip):
                devices.append({
                    "id": "Tasmota-Manual", 
                    "ip": ip, 
                    "name": "tasmota-17.local.", 
                    "type": "Tasmota",
                    "port": 80
                })

    unique_devices = {d['ip']: d for d in devices}.values()
    return list(unique_devices)

def ota_info(ip, device_id):
    """Envia requisição de info para o dispositivo."""
    url = f"http://{ip}:8081/zeroconf/info"
    payload = {"deviceid": str(device_id).strip(), "data": {}}
    try:
        print(f"[*] Enviando INFO para {ip} (DeviceID: {device_id})...")
        # Timeout aumentado para 20s
        response = requests.post(url, json=payload, timeout=20)
        print(f"[HTTP POST] {url} | Status: {response.status_code}")
        print(f"[RESPONSE] {response.text}")
        return response.json()
    except Exception as e:
        return {"error": -1, "message": str(e)}

def ota_unlock(ip, device_id):
    """Envia requisição de unlock para o dispositivo."""
    url = f"http://{ip}:8081/zeroconf/ota_unlock"
    payload = {"deviceid": str(device_id).strip(), "data": {}}
    try:
        print(f"[*] Enviando UNLOCK para {ip}...")
        response = requests.post(url, json=payload, timeout=20)
        print(f"[HTTP POST] {url} | Status: {response.status_code}")
        print(f"[RESPONSE] {response.text}")
        return response.json()
    except Exception as e:
        return {"error": -1, "message": str(e)}

def ota_flash(ip, device_id, download_url, sha256_sum):
    """Envia requisição de flash para o dispositivo."""
    url = f"http://{ip}:8081/zeroconf/ota_flash"
    payload = {
        "deviceid": str(device_id).strip(), 
        "data": {
            "downloadUrl": download_url,
            "sha256sum": sha256_sum
        }
    }
    try:
        print(f"[*] Enviando FLASH para {ip}...")
        print(f"[*] URL: {download_url}")
        response = requests.post(url, json=payload, timeout=20)
        print(f"[HTTP POST] {url} | Status: {response.status_code}")
        print(f"[RESPONSE] {response.text}")
        return response.json()
    except Exception as e:
        return {"error": -1, "message": str(e)}

def run_flash_pipeline(device_id, bin_path):
    """Pipeline principal de flash."""
    if not os.path.exists(bin_path):
        print(f"[!] Erro: Arquivo de firmware '{bin_path}' não encontrado.")
        return

    print(f"[*] Iniciando processo para o dispositivo {device_id}")
    
    # 1. Localizar dispositivo
    devices = discover_devices(timeout=3)
    target = next((d for d in devices if d['id'] == device_id), None)
    
    if not target:
        print(f"[!] Erro: Dispositivo {device_id} não encontrado na rede.")
        print("[*] Dispositivos encontrados:")
        for d in devices:
            print(f" - {d['id']} ({d['ip']})")
        return

    print(f"[*] Dispositivo encontrado no IP: {target['ip']}")

    # 2. Preparar Firmware e Servidor ANTES de tudo
    sha256 = calculate_sha256(bin_path)
    local_ip = get_local_ip()
    file_name = os.path.basename(bin_path)
    download_url = f"http://{local_ip}:{PORT}/{file_name}"
    
    finished_event = threading.Event()
    print(f"[*] Iniciando servidor local em http://{local_ip}:{PORT}...")
    server = start_server(bin_path, finished_event, port=PORT)

    try:
        # 3. Verificar Info (Agora com o servidor rodando)
        print("[*] Obtendo informações do dispositivo...")
        info_res = ota_info(target['ip'], device_id)
        if info_res.get('error') != 0:
            print(f"[!] Erro ao obter info: {info_res}")
            print("[?] Dica: Se der timeout, verifique se o dispositivo não está muito longe do roteador.")
            return

        # 4. OTA Unlock
        print("[*] Desbloqueando OTA...")
        unlock_res = ota_unlock(target['ip'], device_id)
        if unlock_res.get('error') != 0:
            print(f"[!] Falha no Unlock: {unlock_res}")
            return

        # 5. OTA Flash
        print("[*] Enviando comando de Flash...")
        flash_res = ota_flash(target['ip'], device_id, download_url, sha256)
        
        if flash_res.get('error') == 0:
            print("[✓] Comando aceito! Monitorando download...")
            
            # Aguarda o evento de conclusão sinalizado pelo servidor
            is_done = finished_event.wait(timeout=300)
            
            if is_done:
                print("\n" + "="*50)
                print(" [✓] FLASH ENVIADO COM 100% DE SUCESSO! ")
                print("="*50)
                print("\nPRÓXIMOS PASSOS:")
                print(" 1. Retire o dispositivo da tomada.")
                print(" 2. Aguarde 5 segundos.")
                print(" 3. Ligue-o novamente.")
                print(" 4. Aguarde o LED começar a piscar (o Tasmota está iniciando).")
                print(" 5. No seu celular ou PC, procure uma rede Wi-Fi chamada 'tasmota-xxxx'.")
                print(" 6. Conecte-se nela (geralmente abre uma tela de configuração automaticamente).")
                print(" 7. Configure o Wi-Fi da sua casa para o dispositivo conectar.")
                print("\nProcesso concluído! O Sonoff agora é Tasmota.")
                time.sleep(2)
            else:
                print("\n[!] Timeout: O dispositivo parou de solicitar blocos.")
        else:
            print(f"[!] Falha no Flash: {flash_res}")

    except Exception as e:
        # Se for um erro de conexão após o envio bem-sucedido, ignoramos
        if finished_event.is_set():
            pass
        else:
            print(f"\n[!] Ocorreu um erro inesperado: {e}")
    except KeyboardInterrupt:
        print("\n[!] Interrompido pelo usuário.")
    finally:
        server.shutdown()

def main():
    parser = argparse.ArgumentParser(description="Tazmania Sonoff CLI - Flash Tasmota via OTA")
    subparsers = parser.add_subparsers(dest="command")

    # Comando List
    subparsers.add_parser("list", help="Listar dispositivos Sonoff DIY e Tasmota na rede")

    # Comando Flash
    flash_parser = subparsers.add_parser("flash", help="Flash firmware em um dispositivo")
    flash_parser.add_argument("device_id", help="ID do dispositivo (ex: 10024edbcb)")
    flash_parser.add_argument("bin_path", help="Caminho para o arquivo .bin")

    args = parser.parse_args()

    if args.command == "list":
        devices = discover_devices(timeout=5)
        if not devices:
            print("Nenhum dispositivo encontrado.")
        else:
            print("\n" + "="*85)
            print(f"{'TIPO':<15} | {'ID / NOME':<25} | {'IP':<15} | {'PORTA':<6}")
            print("-" * 85)
            for d in devices:
                print(f"{d['type']:<15} | {d['id']:<25} | {d['ip']:<15} | {d['port']:<6}")
            print("="*85 + "\n")
    
    elif args.command == "flash":
        run_flash_pipeline(args.device_id, args.bin_path)
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
