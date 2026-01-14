# Laboratório 7 - Aprendizado Federado (Federated Learning)

## Alunos

- Johann Jakob Schmitz Bastos
- Luana da Ros Almeida

## Disciplina

Segurança em Sistemas Computacionais

## Objetivo

Executar a atividade 2: Implementar um sistema de aprendizado federado descentralizado utilizando o framework Flower em um cenário mais próximo da realidade, separando explicitamente o código do cliente e do servidor federado e executando em processos diferentes.

## Requisitos

### Dependências do Sistema

- Python 3.10
- pip (gerenciador de pacotes Python)

### Dependências Python

```bash
pip install -r requirements.txt
```

## Execução

### Opção 1: Script Automático

O script `run_federated.sh` inicia automaticamente o servidor e N clientes em terminais separados:

```bash
./run_federated.sh 5
```

Onde `5` é o número de clientes a serem iniciados (cid 0 a 4).

**Comportamento:**

- Servidor inicia primeiro e mantém terminal aberto
- 5 clientes iniciam em sequência, cada um em seu próprio terminal
- Terminais dos clientes fecham automaticamente após conclusão
- Terminal do servidor permanece aberto para visualizar resultados

### Opção 2: Execução Manual

**Terminal 1 - Servidor:**

```bash
python server.py
```

**Terminal 2+ - Clientes (um por terminal):**

```bash
python client.py --cid 0
python client.py --cid 1
python client.py --cid 2
# ... etc
```

### Conjunto de Dados

- **Dataset**: MNIST (dígitos manuscritos 0-9)
- **Distribuição**: IID (Independente e Identicamente Distribuído)
- **Particionamento**: Dados divididos equitativamente entre clientes
- **Tamanho**: ~60k imagens de treino, ~10k de teste

## Licença

Este projeto está sob licença MIT. Veja LICENSE para detalhes.
