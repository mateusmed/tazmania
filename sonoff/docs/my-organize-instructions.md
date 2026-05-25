


download de releases
https://ota.tasmota.com/tasmota/release/


video de orientação - mensão honrosa:
https://www.youtube.com/watch?v=F2-qqVa_ZZo


- conectar o dispositivo ao eWeLink
    - para obter informações MAC address
    - e deviceId

- entrar em modo de pareamento via wifi
  (led piscando consecutivamente - aparentemente tem 2 modos)
  - senha 12345678
  - o modo via pareamento simples
  - e o modo via pareamento se conectando na rede do dispositivo
  ( precisamos acessar esse modo )
    - conecte rede começada por ITDEA
    - mermaneca conectado mesmo sem internet
    - adicione o ip: 10.10.7.1
        - adicione sua rede 2.5 wifi
        - adicione sua senha
        - é necessario obter uma mensagem de sucesso
    - conecte o seu computador na mesma rede
        - para descobrir o ip rode o comando:
            - arp -a
        - ou utilize o macAdress
          mmed@freedom:~/developer/workspaceMateus$ arp -a | grep -i "E8:DB:84:64:B7:EA"
          ? (192.168.1.15) at e8:db:84:64:b7:ea [ether] on wlo1
    - verifique a conexao substituindo ip do dispositivo e device id (se obter sucesso você conseguiu)

fazendo a requisição:

  curl --location 'http://192.168.1.15:8081/zeroconf/info' \
  --header 'Content-Type: application/json' \
  --data '{
  "deviceid": "10024edbcb",
  "data": { }
  }'


depois debloqueie o a gravação por flash OTA:

curl --location 'http://192.168.1.15:8081/zeroconf/ota_unlock' \
--header 'Content-Type: application/json' \
--data '{
"deviceid": "10024edbcb",
"data": { }
}'

depois suba o servidor:
 na pasta 13.3.0

e escreva a nova imagem OTA, com a requisição:


curl --location 'http://192.168.1.15:8081/zeroconf/ota_flash' \
--header 'Content-Type: application/json' \
--data '{
"deviceid": "10024edbcb",
"data": {
"downloadUrl": "http://192.168.1.9:8000/tasmota-lite.bin",
"sha256sum": "936122a4830cc0ede195205cb212b60192bd0fc6970bb8d04f9a50e6806fde82"
}
}'


---

## Configurações Finais (Pós-Flash)

Após o flash ser concluído com sucesso, o dispositivo irá reiniciar e criar um ponto de acesso Wi-Fi próprio (geralmente `tasmota-xxxx`). Siga os passos abaixo:

1.  **Conexão Inicial:** Conecte-se à rede Wi-Fi do Tasmota e configure o Wi-Fi da sua casa.
2.  **Acesso:** Acesse o IP que o seu roteador atribuiu ao dispositivo.
3.  **Configuração de Template (Para Sonoff Mini R2):**
    O Tasmota vem "vazio" por padrão. Para que os pinos (GPIO) e o relé funcionem corretamente, você deve aplicar um **Template**:
    *   No menu principal, vá em **Configuration** -> **Configure Template**.
    *   No campo **Template**, cole a seguinte linha:
        ```json
        {"NAME":"Sonoff MINIR2","GPIO":[17,0,0,0,9,0,0,0,21,157,0,0,0],"FLAG":0,"BASE":1}
        ```
    *   Marque a opção **Activate**.
    *   Clique em **Save**. O dispositivo irá reiniciar.
4.  **Verificação:** Após reiniciar, o botão físico e o relé (On/Off) devem funcionar corretamente na interface web.

---

## Templates de Referência


DEFAULT:
{"NAME":"Generic","GPIO":[1,1,1,1,1,1,1,1,1,1,1,1,1,1],"FLAG":0,"BASE":18}

Para Sonoff Mini
{"NAME":"Sonoff Mini","GPIO":[17,0,0,0,9,0,0,0,21,158,0,0,255],"FLAG":0,"BASE":1}

Para Sonoff Mini R2
{"NAME":"Sonoff MINIR2","GPIO":[17,0,0,0,9,0,0,0,21,157,0,0,0],"FLAG":0,"BASE":1}




