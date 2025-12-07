# Microsoft Rewards Bot 🤖

Bot automático para completar tarefas diárias do Microsoft Rewards.

## ✨ Funcionalidades

- ✅ 3 pesquisas rápidas na página Rewards
- ✅ Completa atividades diárias automaticamente
- ✅ Detecta tarefas já completadas
- ✅ Suporte para múltiplas contas
- ✅ Chrome persistente (mantém login)
- ✅ Agendamento automático (9h e 21h)

## 📋 Requisitos

- Python 3.8+
- Google Chrome instalado
- Windows/Linux

## 🚀 Instalação

1. Clone o repositório:
```bash
git clone https://github.com/snotnatxo777/microsoft-rewards-bot.git
cd microsoft-rewards-bot
```

2. Instale as dependências:
```bash
pip install -r requirements.txt
```

3. Configure suas contas em `config/contas.json`:
```json
{
  "contas": [
    {
      "nome": "Conta Principal",
      "email": "seuemail@outlook.com",
      "senha": "suasenha",
      "ativa": true
    }
  ]
}
```

4. Execute:
```bash
python bot.py
```

## ⚙️ Configuração

- Cada conta abre um Chrome separado
- Login é feito apenas 1x (sessão mantida)
- Chrome fica aberto rodando automaticamente

## ⚠️ Avisos

- Use por sua conta e risco
- Pode violar Termos de Serviço da Microsoft
- Recomendado para uso educacional

## 📝 Licença

MIT License
```


