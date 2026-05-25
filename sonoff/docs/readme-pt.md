# Sonoff DIY Module - Tazmania

[← back](../README.md)

Este módulo é dedicado à manipulação de dispositivos **Sonoff** que suportam o protocolo **DIY Mode** da Itead. O objetivo principal é facilitar a transição do firmware original (eWeLink) para o **Tasmota** de forma totalmente sem fios (OTA).

---

## Instalando dependencias


```bash
pip install -r requirements.txt
```

---

## Passo a Passo: O Processo de Flash

### 1. Preparar o Hardware (Modo DIY)
Para que os scripts funcionem, o Sonoff precisa estar "aberto" para receber comandos:
1.  Mantenha o botão do dispositivo pressionado por ~5 segundos até o LED piscar em um padrão duplo.
2.  O dispositivo criará uma rede Wi-Fi chamada `ITEAD-XXXXXXXX` (senha: `12345678`).
3.  Conecte seu celular ou PC nesta rede e acesse `http://10.10.7.1`.
4.  Configure o SSID e a Senha da **sua rede Wi-Fi local** (2.4GHz).
5.  O dispositivo irá reiniciar e se conectar à sua rede.

### 2. Buscando/identificando o Dispositivo
Com seu computador na mesma rede que o Sonoff, execute:
```bash
python3 tazmania-sonoff.py list
```
Anote o **Device ID** (ex: `10024edbcb`) e o **IP**.

### 3. Executar o Flash
Escolha a imagem desejada na pasta `images/` e rode o comando:
```bash
# Exemplo:
python3 tazmania-sonoff.py flash <DEVICE_ID> images/13.3.0/tasmota-lite.bin
```
**O que acontece agora?**
- O script calcula o Checksum (SHA256) do arquivo.
- O servidor sobe na porta `8000`.
- O comando de desbloqueio e flash é enviado.
- Você verá uma barra de progresso conforme o Sonoff baixa os blocos.

### 4. Configuração Tasmota
Assim que o progresso chegar a 100%, o dispositivo reiniciará como um ponto de acesso **Tasmota-XXXX**.
- Conecte nele e aplique o **Template** correto.

r2-mini:

``` 
{"NAME":"Sonoff MINIR2","GPIO":[17,0,0,0,9,0,0,0,21,157,0,0,0],"FLAG":0,"BASE":1} 
```
---

## Dicas e Solução de Problemas

*   **Timeout no Flash:** Se o download começar mas parar, verifique se o sinal do Wi-Fi está forte. O Sonoff é sensível a perdas de pacotes durante o flash.
*   **Dispositivo não aparece no `list`:** O mDNS pode ser bloqueado por firewalls ou roteadores. Use o `diagnostico.py` informando o IP manualmente no script para validar a comunicação.



## detalhes/arquitetura do Módulo

### 1. `tazmania-sonoff.py` (O Orquestrador)
O script principal que gerencia todo o ciclo de vida do flash.
*   **Descoberta (Discovery):** Utiliza a biblioteca `zeroconf` para localizar dispositivos anunciando `_ewelink._tcp.local` na rede.
*   **Servidor Integrado:** Inicia automaticamente uma instância do `server/ota_server.py` em uma thread separada para servir o arquivo `.bin`.
*   **Protocolo DIY:** Implementa as chamadas REST (`info`, `ota_unlock`, `ota_flash`) exigidas pelo dispositivo.

### 2. `server/ota_server.py` (Servidor de Precisão)
Um servidor HTTP customizado que resolve o maior problema do flash OTA em dispositivos Sonoff: a exigência de **Range Requests**.
*   O Sonoff não baixa o arquivo inteiro de uma vez; ele solicita blocos específicos (HTTP 206 Partial Content).
*   Este servidor monitora e exibe o progresso real do download feito pelo hardware.

### 3. `diagnostico.py` (Sonda de Rede)
Um utilitário simples para quando a descoberta automática (mDNS) falha. Ele tenta realizar um "handshake" com IPs específicos para confirmar se o dispositivo está no modo DIY e ouvindo na porta `8081`.

---

*Manual gerado para o ecossistema Tazmania.*
