import os
import pandas as pd
import ollama
import datetime
from flask import Flask, request, jsonify, render_template, redirect, url_for, flash, session, make_response
from werkzeug.utils import secure_filename
from functools import wraps


app = Flask(__name__)
app.secret_key = 'chave_super_secreta_squad7' 
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])


db = {
    "transacoes": [], 
    "logs": [],       
    "analises_ia": [],
    "usuarios": {
        "analista": {"pass": "123", "role": "Analista de Compliance"},
        "gerente": {"pass": "123", "role": "Gestor de Riscos"},
        "auditor": {"pass": "123", "role": "Auditor Externo"}
    }
}


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def registrar_log(acao, usuario):
    log = {
        "id": len(db["logs"]) + 1,
        "data_hora": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "usuario": usuario,
        "acao": acao,
        "status": "SUCESSO"
    }
    db["logs"].append(log)

def analisar_transacao_regra_simples(linha, arquivo_origem):
    """Regra rápida (Python) para popular a tabela imediatamente"""
    valor = float(linha['Valor'])
    status = "SUSPEITA" if valor > 100000 else "NORMAL"
    justificativa = "Movimentação compatível." if status == "NORMAL" else "Valor excede limite regulatório de R$ 100k."
    
    return {
        "id_transacao": len(db["transacoes"]) + 1,
        "arquivo": arquivo_origem,
        "valor": valor,
        "status": status,
        "justificativa": justificativa,
        "data_processamento": datetime.datetime.now().strftime("%Y-%m-%d")
    }

def analisar_com_ia_ollama(df, filename):
    """
    Envia os dados para o Llama 3 processar com o prompt detalhado.
    """
    try:
       
        
        summary = df.head(50).to_csv(index=False)

     
        ollama_prompt = (
            "Aqui está um resumo de transações e uma amostra dos dados:\n"
            f"{summary}\n\n"
            "Com base nestes dados, forneça uma análise indentificando possiveis transaçoes anormais ou suspeitas./n/n"

            "Sua tarefa: analisar notas fiscais em formato CSV e classificar cada linha em:"
            "- NORMAL"
            "- SUSPEITA"

            "Para cada linha do CSV, você DEVE:"
            "1. Identificar indicadores suspeitos."
            "2. Justificar com base nos critérios regulamentares."
            "3. Classificar segundo o nível de risco."

            "INDICADORES QUE VOCÊ DEVE ANALISAR:"

            "1. Valor acima do perfil do cliente" 
            "- Valores muito acima da média histórica."
            "- Conta nova movimentando valores altos."
            "- Operações incompatíveis com renda ou atividade."
            "- Transações com valor acima de R$100.000 devem ser marcadas como suspeitas"

            " 2. Fragmentação de valores (smurfing)"
            "- Várias notas em valores próximos de R$ 9.900."
            "- Transações no mesmo dia/horário para o mesmo destino."
            "- Padrão de tentativa de burlar limites de comunicação."

            "3. Destinatário ou remetente sem vínculo claro"
            "- Partes sem relação comercial aparente."
            "- Transferências recorrentes de/pra terceiros desconhecidos."
            "- Possível uso de laranjas."

            "4. Operações internacionais suspeitas"
            "- Países de risco (paraísos fiscais)."
            "- Histórico inconsistente com atividade da empresa."
            "- Pagamentos antecipados sem justificativa."

            "5. Documentação divergente"
            "- Dados inconsistentes entre NF e cadastro."
            "- Alterações constantes de informações."
            "- Indícios de documentos falsos."

            "6. Uso de múltiplos instrumentos financeiros"
            "- Várias origens para o mesmo pagamento."
            "- Mix de PIX + boleto + TED dias antes."
            "- Combinação de várias contas para emitir uma NF."

            "7. Resistência a fornecer informações"
            "- Descrição da NF vaga ou inexistente."
            "- Ausência de justificativas econômicas."
            "- Falta de documentação de suporte."

            " 8. Aumento brusco após inatividade"
            "- Conta parada emitindo NFs elevadas."
            "- Crescimento abrupto da movimentação."
            "- Mudança no padrão comportamental."

            "9. Recorrência de padrões suspeitos"
            "- Ciclagem de valores entre contas."
            "- NFs repetidas com valores próximos."
            "- Vínculos entre contas por endereço, IP ou CNPJ."

            "E passe a classificação em formato de tabela, com as colunas:"
            "Coluna 1: nome do arquivo"

            "Responda em português."
        )

    
        response = ollama.chat(
            model='llama3', 
            messages=[{'role': 'user', 'content': ollama_prompt}]
        )
        
        return response['message']['content']

    except Exception as e:
        print(f"Erro no Ollama: {e}")
        return f"Não foi possível gerar a análise de IA: {str(e)}"



@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.form.get('username')
        pwd = request.form.get('password')
        if user in db['usuarios'] and db['usuarios'][user]['pass'] == pwd:
            session['user'] = user
            session['role'] = db['usuarios'][user]['role']
            registrar_log("Login realizado", user)
            return redirect(url_for('dashboard'))
        flash('Credenciais inválidas.')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    total_transacoes = len(db['transacoes'])
    suspeitas = len([t for t in db['transacoes'] if t['status'] == 'SUSPEITA'])
    valor_total = sum(t['valor'] for t in db['transacoes'])
    
   
    ultima_analise_ia = db['analises_ia'][-1] if db['analises_ia'] else "Nenhuma análise de IA realizada ainda."

    return render_template('dashboard.html', 
                           total=total_transacoes, 
                           suspeitas=suspeitas, 
                           valor_total=f"{valor_total:,.2f}",
                           role=session['role'],
                           analise_ia=ultima_analise_ia)

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        files = request.files.getlist('file')
        processados = 0
        
        for file in files:
            if file and file.filename.endswith('.csv'):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                try:
                    df = pd.read_csv(filepath)
                    
                 
                    if 'Valor' in df.columns:
                        for _, row in df.iterrows():
                            transacao = analisar_transacao_regra_simples(row, filename)
                            db['transacoes'].append(transacao)
                    
                   
                    resultado_ia = analisar_com_ia_ollama(df, filename)
                    db['analises_ia'].append(resultado_ia)
                    
                    processados += 1

                except Exception as e:
                    flash(f"Erro ao processar {filename}: {e}")
        
        registrar_log(f"Upload e Análise IA de {processados} arquivos", session['user'])
        flash(f'{processados} arquivos analisados pelo Llama com sucesso!')
        return redirect(url_for('dashboard')) # Redireciona para dashboard para ver o texto da IA

    return render_template('upload.html')

@app.route('/relatorios')
@login_required
def relatorios():
    tipo = request.args.get('tipo', 'todos')
    lista = db['transacoes']
    if tipo == 'suspeitas':
        lista = [t for t in lista if t['status'] == 'SUSPEITA']
    return render_template('relatorios.html', transacoes=lista)

@app.route('/logs')
@login_required
def logs():
    return render_template('logs.html', logs=db['logs'])

@app.route('/exportar/<tipo>')
@login_required
def exportar(tipo):
    if tipo == 'transacoes':
        df = pd.DataFrame(db['transacoes'])
        filename = 'relatorio_transacoes.csv'
    else:
        df = pd.DataFrame(db['logs'])
        filename = 'logs_auditoria.csv'
        
    response = make_response(df.to_csv(index=False))
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    response.headers["Content-Type"] = "text/csv"
    return response

if __name__ == '__main__':
    
    app.run(debug=True)