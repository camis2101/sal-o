# Sistema Salão da Leila

## Como Rodar

### 1. Instale as dependências
```bash
pip install flask
```

### 2. Inicie o sistema
```bash
python app.py
```

### 3. Acesse no navegador
```
http://localhost:5000

```

## Acessos de Teste

###  Administradora

* Email: `leila@salao.com`
* Senha: `leila123`

###  Cliente

* Telefone: `(11) 98765-4321`
* Senha: `123456`


##  Estrutura de Arquivos

```
salao_leila/
├── app.py              ← Servidor principal 
├── salao_leila.db      ← Banco de dados 
├── README.md
└── templates/
    ├── base.html       ← Layout base 
    ├── index.html      ← Página inicial
    ├── cliente.html    ← Área do cliente
    ├──login.html       ← Área de login
    ├──proprietaria.html ← Painel de gestão
    
```

---

###  Funcionalidades Implementadas

###  Área do Cliente
- Cadastro / login por telefone
- Agendamento de um ou mais serviços com total estimado
- Seleção de data e horário disponível
- Alteração de agendamentos (bloqueado se faltar ≤ 2 dias → mensagem para ligar)
- Cancelamento com mesma regra dos 2 dias
- **Sugestão automática** para agrupar serviços na mesma semana
- Histórico de agendamentos por período com detalhes e total gasto

###  Painel da Proprietária
- Listagem de agendamentos com filtro por período e status
- Confirmação de agendamentos (com notificação simulada)
- Conclusão de serviços
- Edição de qualquer agendamento sem restrição de prazo
- Gerenciamento de status: pendente → confirmado → concluído / cancelado

###  Relatórios Gerenciais
- Navegação por semanas (atual e anteriores)
- Cards com: total de agendamentos, receita, concluídos
- Gráfico de barras com receita das últimas 8 semanas
- Top 5 serviços mais solicitados com receita por serviço
- Distribuição de agendamentos por dia da semana

###  Técnico
- Banco: **SQLite** (zero configuração, arquivo local)
- Backend: **Flask** (Python)
- Frontend: HTML/CSS/JS puro (sem dependências externas pesadas)
- Dados de demonstração carregados automaticamente

