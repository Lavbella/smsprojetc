
import streamlit as st
import pandas as pd
from datetime import datetime, timezone
import requests
import xml.etree.ElementTree as ET

# --- FUNÇÃO DE ENVIO ---
def enviar_sms(ambiente, username, password, mensagem, lista_contactos, remetente):
    # 1. Definição de URLs conforme a documentação 2.1
    if ambiente == "Produção":
        wsdl = "https://smsexpress.cloud.meoempresas.pt/smsexpress-wsdl/SubmissionManager2.wsdl2"
        endpoint = "https://smsexpress.cloud.meoempresas.pt/ws-smsexpress-wsdl2/services/SubmissionManager2"
    else:
        wsdl = "https://smsexpressteste.cloud.meoempresas.pt/smsexpress-wsdl/SubmissionManager2.wsdl2"
        endpoint = "https://smsexpressteste.cloud.meoempresas.pt/ws-smsexpress-wsdl2/services/SubmissionManager2"


   # Criar a lista de itens XML
    recipients_xml = "".join(
        [f"<ns2:item>{n}</ns2:item>" for n in lista_contactos]
    )


    # XML Rigoroso: Sem prefixos nos filhos e ordem exata dos campos
   
    soap_xml = f"""
        <soapenv:Envelope
        xmlns:soapenv="http://www.w3.org/2003/05/soap-envelope"
        xmlns:tns="http://ptinovacao.pt/madserv/ws/smsexpress/submissionmanager"
        xmlns:ns1="http://data.common.smsexpress.ws.madserv.ptinovacao.pt"
        xmlns:ns2="http://data.submissionmanager.smsexpress.ws.madserv.ptinovacao.pt"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">


        <soapenv:Body>

        <tns:sendSmsSubmission>

        <tns:authentication>
            <ns1:application xsi:nil="true"/>
            <ns1:password>{password}</ns1:password>
            <ns1:username>{username}</ns1:username>
        </tns:authentication>

        <tns:submission>

            <ns2:contactLists xsi:nil="true"/>
            <ns2:deliveryDate>{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]}Z</ns2:deliveryDate>
            <ns2:notification>false</ns2:notification>
            <ns2:notificationRecipient xsi:nil="true"/>
            <ns2:notificationType xsi:nil="true"/>

            <ns2:recipients>
                {recipients_xml}
            </ns2:recipients>

            <ns2:sender>{remetente}</ns2:sender>
            <ns2:validity>6</ns2:validity>
            <ns2:userDataHeader/>

            <ns2:alphabet xsi:nil="true"/>
            <ns2:message>{mensagem}</ns2:message>
            <ns2:substitutions xsi:nil="true"/>
            <ns2:useSubstitutions>false</ns2:useSubstitutions>

        </tns:submission>

        </tns:sendSmsSubmission>

        </soapenv:Body>
        </soapenv:Envelope>"""

    # --- COLOCA AQUI ---
    #st.subheader("Debug: XML Gerado")
    with st.expander("Debug: XML Gerado"):
        st.code(soap_xml, language='xml')
    # 


    headers = {
        "Content-Type": 'application/soap+xml; charset=utf-8; action="urn:sendSmsSubmission"'
    }

   
    try:
        response = requests.post(
            endpoint,
            data=soap_xml.encode("utf-8"),
            headers=headers
        )

        res_text = response.text

        # 1️⃣ Erro SOAP real
        if "<soapenv:Fault" in res_text or "<Fault>" in res_text:
            return {
                "sucesso": False,
                "mensagem": "Erro SOAP",
                "resposta_raw": res_text
            }

        # 2️⃣ Submissão aceite (com ou sem return)
        if "sendSmsSubmissionResponse" in res_text:
            return {
                "sucesso": True,
                "mensagem": "SMS submetido com sucesso",
                "resposta_raw": res_text
            }

        # 3️⃣ Resposta inesperada
        return {
            "sucesso": False,
            "mensagem": "Resposta inesperada do servidor",
            "resposta_raw": res_text
        }

    except Exception as e:
        return {
            "sucesso": False,
            "mensagem": f"Erro de ligação: {str(e)}",
            "resposta_raw": None
        }


def formatar_numero(n):
    num = str(n).replace(" ", "").replace("+", "").split(".")[0]
    if num.startswith("351") and len(num) == 12:
        num = num[3:]
    return num if len(num) == 9 and num.isdigit() else None


def parse_resposta_sms(xml_text):
    ns = {
        "soap": "http://www.w3.org/2003/05/soap-envelope",
        "tns": "http://ptinovacao.pt/madserv/ws/smsexpress/submissionmanager",
        "ns2": "http://data.submissionmanager.smsexpress.ws.madserv.ptinovacao.pt",
    }

    root = ET.fromstring(xml_text)

    retorno = root.find(".//tns:return", ns)
    if retorno is None:
        return None

    return {
        "id": retorno.findtext("ns2:id", default=None, namespaces=ns),
        "status": retorno.findtext("ns2:status", default=None, namespaces=ns),
        "message": retorno.findtext("ns2:message", default=None, namespaces=ns),
    }


# --- INTERFACE STREAMLIT ---
st.set_page_config(page_title="SMS Express Bulk", page_icon="✉️")
st.title("✉️ Envio Massivo SMS Express")

# --- BARRA LATERAL (Credenciais) ---
with st.sidebar:
    st.header("🔑 Autenticação")
    user_input = st.text_input("Utilizador", placeholder="ex:user")
    pass_input = st.text_input("Password", type="password")
    
    st.divider()
    
    st.header("⚙️ Configurações")
    remetente = st.text_input("Remetente", value="XXXX", max_chars=11)
    ambiente = st.radio("Ambiente", ["Produção", "Pré-Produção"])

# --- CORPO PRINCIPAL ---
mensagem = st.text_area("Mensagem SMS", placeholder="Escreva a sua mensagem aqui...")
st.caption(f"Caracteres: {len(mensagem)} | SMS: {(len(mensagem)//161)+1}")

upload_file = st.file_uploader("Carregar CSV de Contactos", type=["csv"])

if upload_file is not None:
    # 1. Forçamos o separador mais comum (ponto e vírgula) 
    # Se não funcionar, o código tenta vírgula logo a seguir
    try:
        df = pd.read_csv(upload_file, sep=';', engine='python')
        if len(df.columns) < 2: # Se só detetou 1 coluna, talvez o separador seja vírgula
            upload_file.seek(0)
            df = pd.read_csv(upload_file, sep=',', engine='python')
    except:
        st.error("Erro ao ler o ficheiro. Verifique o formato.")

    # 2. LIMPEZA CRÍTICA: Remove espaços em branco dos nomes das colunas
    # Isto resolve o problema de "des tinatario" aparecer separado
    df.columns = [str(c).strip().replace(" ", "") for c in df.columns]
    
    # Mostrar as colunas reais para o utilizador escolher
    col_phone = st.selectbox("Selecione a coluna dos números:", df.columns)
    
    # 3. EXTRAÇÃO DO NÚMERO
    def extrair_numero(valor):
        # Se a célula tiver "961234567,alguma_coisa", pegamos só no número
        bruto = str(valor).split(',')[0].strip()
        return formatar_numero(bruto)

    numeros_brutos = df[col_phone].dropna().tolist()
    numeros_limpos = [extrair_numero(n) for n in numeros_brutos if extrair_numero(n)]
    
    st.info(f"📊 {len(numeros_limpos)} contactos válidos detetados.")
    
 # --- O BOTÃO DEVE ESTAR AQUI (Dentro do bloco do upload) ---
    st.divider()
    if st.button("🚀 ENVIAR SMS AGORA", type="primary"):
        if not user_input or not pass_input:
            st.warning("⚠️ Introduza o utilizador e a password na barra lateral.")
        elif not mensagem:
            st.error("❌ A mensagem não pode estar vazia.")
        elif not numeros_limpos:
            st.error("❌ Não existem números válidos para enviar.")
        else:
            with st.spinner("A processar envio para a MEO..."):
                # Chama a função que criámos com o create_service
                res = enviar_sms(ambiente, user_input, pass_input, mensagem, numeros_limpos, remetente)
                
                if res["sucesso"]:
                    st.success(f"✅ {res['mensagem']}")
                    
                    # Tentamos extrair retorno funcional
                    dados = parse_resposta_sms(res["resposta_raw"])

                    if "id" in dados and dados["id"]:
                        st.info(f"📨 ID da submissão: {dados['id']}")

                    if "message" in dados and dados["message"]:
                        st.info(f"ℹ️ Mensagem recebida: {dados['message']}")

                else:
                    st.error(f"❌ {res['mensagem']}")

                with st.expander("Resposta completa do servidor"):
                    st.code(res["resposta_raw"], language="xml")



    # Mostrar pré-visualização para confirmar que não está "partido"
    if st.checkbox("Visualizar dados lidos"):
        st.write(df.head())
