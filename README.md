# Implementação de Hashing Extensível em Python

Este projeto é uma implementação em Python da estrutura de dados de **Hashing Extensível**, um método de hashing dinâmico projetado para gerenciar grandes volumes de dados em disco de forma eficiente. A estrutura se adapta dinamicamente ao volume de dados, crescendo (através da duplicação do diretório) e encolhendo (através da fusão de buckets) conforme necessário.

## Estrutura

O sistema utiliza dois arquivos principais para persistir os dados:

1.  **`diretorio.dat`**: Armazena o **Diretório**, que contém a profundidade global e um array de ponteiros (RRNs - Registros de Número Relativo) para os buckets.
2.  **`buckets.dat`**: Armazena os **Buckets**, que são blocos de tamanho fixo onde as chaves são de fato guardadas. Cada bucket possui uma profundidade local.

## Funcionalidades

* **Inserção Dinâmica**: Insere chaves e, caso um bucket fique cheio, realiza a divisão do bucket. Se necessário, o diretório é duplicado para acomodar a nova estrutura.
* **Remoção com Fusão**: Remove chaves e tenta fundir buckets "amigos" que ficam com poucos elementos, podendo levar à redução do diretório e otimização do espaço.
* **Busca Eficiente**: Localiza chaves rapidamente calculando o hash e acessando o diretório.
* **Persistência em Disco**: Todas as estruturas são salvas em arquivos binários, permitindo que o estado do hashing seja mantido entre execuções.

## Como Usar

O script é executado via linha de comando e aceita três flags principais.

### 1. Executar Operações em Lote (`-e`)

Lê um arquivo de texto com operações de inserção (`i`), remoção (`r`) ou busca (`b`) e as executa em sequência. **Atenção:** Usar esta flag irá apagar os arquivos `diretorio.dat` e `buckets.dat` existentes e criar uma nova estrutura do zero.

**Comando:**
```bash
python seu_script.py -e operacoes.txt
```

**Formato do `operacoes.txt`:**
Cada linha deve conter uma operação e uma chave inteira, separadas por espaço.
```
i 10
i 20
i 30
b 20
r 10
```

### 2. Imprimir o Diretório (`-pd`)

Exibe o estado atual do diretório, incluindo sua profundidade global e os ponteiros para os buckets.

**Comando:**
```bash
python seu_script.py -pd
```

### 3. Imprimir os Buckets (`-pb`)

Exibe o conteúdo de todos os buckets armazenados no arquivo `buckets.dat`.

**Comando:**
```bash
python seu_script.py -pb
```

## Configuração

É possível alterar o tamanho máximo de chaves que um bucket pode armazenar modificando a constante `TAM_MAX_BUCKET` no início do script.