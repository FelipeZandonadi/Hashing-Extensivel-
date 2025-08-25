import sys
import os
from struct import pack, unpack, calcsize

# =====================================================================================
# CONFIGURACAO
# =====================================================================================

TAM_MAX_BUCKET = 5
# Valor que representa um espaço vazio para uma chave no bucket.
CHAVE_VAZIA = -1

# =====================================================================================
# CONSTANTES E FORMATOS (Não alterar)
# =====================================================================================
# Formato para empacotar/desempacotar números inteiros (4 bytes).
FORMATO_NUMERO = "i"
# Formato para um bucket: profundidade local, contador de chaves, e as chaves.
FORMATO_BK = f"{2 + TAM_MAX_BUCKET}i"
# Tamanho em bytes de um bucket no arquivo.
SIZEOF_BK = calcsize(FORMATO_BK)
# Tamanho em bytes de um número inteiro no arquivo.
SIZEOF_NUMERO = calcsize(FORMATO_NUMERO)
# Nomes dos arquivos de dados.
ARQUIVO_DIRETORIO = "diretorio.dat"
ARQUIVO_BUCKETS = "buckets.dat"


class Bucket:
    """
    Representa um bucket em memória.
    Contém a profundidade local, o número de chaves e a lista de chaves.
    """
    def __init__(self, prof=0, cont=0):
        self.prof = prof
        self.cont = cont
        self.chaves = [CHAVE_VAZIA] * TAM_MAX_BUCKET

    def __str__(self):
        chaves_str = ", ".join(map(str, [k for k in self.chaves if k != CHAVE_VAZIA]))
        return f"Bucket(prof={self.prof}, cont={self.cont}, chaves=[{chaves_str}])"

    def esta_cheio(self):
        """Verifica se o bucket atingiu sua capacidade máxima."""
        return self.cont == TAM_MAX_BUCKET

    def inserir_chave(self, chave):
        """Insere uma chave no primeiro espaço disponível do bucket."""
        if not self.esta_cheio():
            for i in range(TAM_MAX_BUCKET):
                if self.chaves[i] == CHAVE_VAZIA:
                    self.chaves[i] = chave
                    self.cont += 1
                    return True
        return False

    def remover_chave(self, chave):
        """Remove uma chave do bucket."""
        for i in range(TAM_MAX_BUCKET):
            if self.chaves[i] == chave:
                self.chaves[i] = CHAVE_VAZIA
                self.cont -= 1
                self.chaves.sort(key=lambda x: x == CHAVE_VAZIA)
                return True
        return False

    def obter_chaves(self):
        """Retorna uma lista com as chaves válidas do bucket."""
        return [k for k in self.chaves if k != CHAVE_VAZIA]


class Diretorio:
    """
    Representa o diretório em memória.
    Contém a profundidade global e a lista de referências para os buckets.
    """
    def __init__(self, prof_dir=0):
        self.prof_dir = prof_dir
        self.refs = [0]

    def obter_tamanho(self):
        """Calcula o tamanho do diretório com base na profundidade global."""
        return 2 ** self.prof_dir


class HashingExtensivel:
    """
    Classe principal que gerencia a estrutura de Hashing Extensível.
    Coordena as operações entre o diretório em memória e os arquivos de dados.
    """
    def __init__(self):
        self.dir = None
        self.arq_bk = None
        self._inicializacao()

    # --- Métodos de Inicialização e Finalização ---

    def _inicializacao(self):
        """
        Prepara o sistema para operação.
        Carrega um hashing existente ou cria um novo se os arquivos não existirem.
        """
        self.dir = Diretorio()
        if os.path.exists(ARQUIVO_DIRETORIO) and os.path.exists(ARQUIVO_BUCKETS):
            self._carregar_hashing()
        else:
            self._criar_novo_hashing()

    def _carregar_hashing(self):
        """Carrega a estrutura de hashing (diretório e buckets) dos arquivos."""
        self.arq_bk = open(ARQUIVO_BUCKETS, "rb+")
        with open(ARQUIVO_DIRETORIO, "rb") as arq_dir:
            prof_dir_bytes = arq_dir.read(SIZEOF_NUMERO)
            if not prof_dir_bytes: return
            self.dir.prof_dir = unpack(FORMATO_NUMERO, prof_dir_bytes)[0]

            num_refs = self.dir.obter_tamanho()
            formato_refs = f"{num_refs}i"
            refs_bytes = arq_dir.read(calcsize(formato_refs))
            self.dir.refs = list(unpack(formato_refs, refs_bytes))

    def _criar_novo_hashing(self):
        """Cria os arquivos de diretório e buckets para um novo hashing."""
        self.arq_bk = open(ARQUIVO_BUCKETS, "wb+")
        primeiro_bucket = Bucket(prof=0, cont=0)
        self._escrever_bucket(0, primeiro_bucket)
        self.dir.prof_dir = 0
        self.dir.refs = [0]

    def finalizacao(self):
        """
        Salva o estado atual do diretório no arquivo e fecha os arquivos.
        """
        if self.arq_bk:
            with open(ARQUIVO_DIRETORIO, "wb") as arq_dir:
                arq_dir.write(pack(FORMATO_NUMERO, self.dir.prof_dir))
                formato_refs = f"{len(self.dir.refs)}i"
                arq_dir.write(pack(formato_refs, *self.dir.refs))
            self.arq_bk.close()

    # --- Métodos de Leitura e Escrita de Buckets ---

    def _ler_bucket(self, rrn):
        """Lê um bucket do arquivo de buckets a partir de seu RRN."""
        self.arq_bk.seek(rrn * SIZEOF_BK)
        bucket_bytes = self.arq_bk.read(SIZEOF_BK)
        if len(bucket_bytes) < SIZEOF_BK:
            return None # RRN inválido ou final do arquivo
        
        dados_bucket = unpack(FORMATO_BK, bucket_bytes)
        bucket = Bucket(prof=dados_bucket[0], cont=dados_bucket[1])
        bucket.chaves = list(dados_bucket[2:])
        return bucket

    def _escrever_bucket(self, rrn, bucket):
        """Escreve um objeto Bucket no arquivo de buckets em um RRN específico."""
        self.arq_bk.seek(rrn * SIZEOF_BK)
        bucket_bytes = pack(FORMATO_BK, bucket.prof, bucket.cont, *bucket.chaves)
        self.arq_bk.write(bucket_bytes)

    def _adicionar_novo_bucket(self, bucket):
        """Adiciona um novo bucket no final do arquivo e retorna seu RRN."""
        self.arq_bk.seek(0, os.SEEK_END)
        rrn = self.arq_bk.tell() // SIZEOF_BK
        self._escrever_bucket(rrn, bucket)
        return rrn

    # --- Lógica Principal do Hashing ---

    def _gerar_endereco(self, chave, profundidade):
        """
        Calcula o endereço no diretório para uma dada chave.
        Usa os 'profundidade' bits menos significativos da chave.
        """
        if profundidade == 0:
            return 0
        return chave & ((1 << profundidade) - 1)

    def op_buscar(self, chave):
        """
        Busca uma chave no hashing.
        Retorna (True, RRN, Bucket) se encontrada, ou (False, RRN, Bucket) caso contrário.
        """
        endereco = self._gerar_endereco(chave, self.dir.prof_dir)
        rrn_bucket = self.dir.refs[endereco]
        bucket = self._ler_bucket(rrn_bucket)

        if bucket and chave in bucket.obter_chaves():
            return True, rrn_bucket, bucket
        return False, rrn_bucket, bucket

    def op_inserir(self, chave):
        """
        Tenta inserir uma chave no hashing.
        Retorna True para sucesso, False se a chave já existe.
        """
        encontrou, rrn_bucket, bucket = self.op_buscar(chave)
        if encontrou:
            print(f"> Inserção da chave {chave}: Falha - Chave duplicada.")
            return False

        if not bucket.esta_cheio():
            bucket.inserir_chave(chave)
            self._escrever_bucket(rrn_bucket, bucket)
            print(f"> Inserção da chave {chave}: Sucesso.")
        else:
            # bucket cheio, dividir e redistribuir.
            self._dividir_bucket(rrn_bucket, bucket, chave)
            print(f"> Inserção da chave {chave}: Sucesso.")
        return True

    def _dividir_bucket(self, rrn_bucket_cheio, bucket_cheio, nova_chave):
        """Gerencia a divisão de um bucket cheio e redistribui as chaves (incluindo a nova)."""
        if bucket_cheio.prof == self.dir.prof_dir:
            self._dobrar_diretorio()
            self.dir.prof_dir += 1

        bucket_cheio.prof += 1
        novo_bucket_obj = Bucket(prof=bucket_cheio.prof)
        rrn_novo_bucket = self._adicionar_novo_bucket(novo_bucket_obj)

        self._atualizar_referencias_diretorio(rrn_bucket_cheio, rrn_novo_bucket, bucket_cheio.prof)

        chaves_para_redistribuir = bucket_cheio.obter_chaves() + [nova_chave]
        
        bucket_cheio.cont = 0
        bucket_cheio.chaves = [CHAVE_VAZIA] * TAM_MAX_BUCKET

        for k in chaves_para_redistribuir:
            endereco = self._gerar_endereco(k, self.dir.prof_dir)
            rrn_alvo = self.dir.refs[endereco]
            
            if rrn_alvo == rrn_bucket_cheio:
                bucket_cheio.inserir_chave(k)
            else:
                novo_bucket_obj.inserir_chave(k)

        self._escrever_bucket(rrn_bucket_cheio, bucket_cheio)
        self._escrever_bucket(rrn_novo_bucket, novo_bucket_obj)

    def _dobrar_diretorio(self):
        """Dobra o tamanho do diretório, duplicando cada referência."""
        aux = []
        for i in range(self.dir.obter_tamanho()):
            for _ in range(2):
                aux.append(self.dir.refs[i])

        self.dir.refs = aux

    def _atualizar_referencias_diretorio(self, rrn_antigo, rrn_novo, nova_prof_local):
        """Atualiza as referências do diretório após uma divisão."""
        padrao_distintivo = 1 << (nova_prof_local - 1)
        
        for i in range(len(self.dir.refs)):
            # Se i-ésimo bit menos significativo for 1, aponta para o novo bucket
            if i & padrao_distintivo:
                 # Verifica se a referência atual ainda aponta para o bucket que foi dividido
                if self.dir.refs[i] == rrn_antigo:
                    self.dir.refs[i] = rrn_novo

    def op_remover(self, chave):
        """Remove uma chave do hashing."""
        encontrou, rrn_bucket, bucket = self.op_buscar(chave)
        if not encontrou:
            print(f"> Remoção da chave {chave}: Falha - Chave não encontrada.")
            return False

        bucket.remover_chave(chave)
        self._escrever_bucket(rrn_bucket, bucket)
        print(f"> Remoção da chave {chave}: Sucesso.")
        
        self._tentar_combinar_buckets(rrn_bucket, bucket)

        return True

    def _tentar_combinar_buckets(self, rrn_bucket, bucket):
        """Verifica se um bucket pode ser combinado com seu amigo."""
        if self.dir.prof_dir == 0:
            return

        if bucket.prof < self.dir.prof_dir:
            return

        endereco_bucket = self._encontrar_primeiro_endereco(rrn_bucket)
        if endereco_bucket == -1: return 
        
        bit_amigo = 1 << (bucket.prof - 1)
        endereco_amigo = endereco_bucket ^ bit_amigo
        
        rrn_amigo = self.dir.refs[endereco_amigo]

        if rrn_amigo == rrn_bucket:
            return
            
        bucket_amigo = self._ler_bucket(rrn_amigo)

        if bucket_amigo and bucket_amigo.prof == bucket.prof and (bucket.cont + bucket_amigo.cont) <= TAM_MAX_BUCKET:
            chaves_amigo = bucket_amigo.obter_chaves()
            for k in chaves_amigo:
                bucket.inserir_chave(k)
            
            bucket.prof -= 1
            self._escrever_bucket(rrn_bucket, bucket)
            bucket_amigo.prof = -1
            self._escrever_bucket(rrn_amigo, bucket_amigo)

            for i in range(len(self.dir.refs)):
                if self.dir.refs[i] == rrn_amigo:
                    self.dir.refs[i] = rrn_bucket
            
            self._tentar_diminuir_diretorio()


    def _encontrar_primeiro_endereco(self, rrn):
        """Encontra o primeiro endereço no diretório que aponta para um RRN."""
        for i, ref in enumerate(self.dir.refs):
            if ref == rrn:
                return i
        return -1

    def _tentar_diminuir_diretorio(self):
        """Verifica se o diretório pode ser reduzido pela metade."""
        if self.dir.prof_dir == 0:
            return False

        pode_diminuir = True
        for rrn in set(self.dir.refs):
            bucket = self._ler_bucket(rrn)
            if bucket.prof >= self.dir.prof_dir:
                pode_diminuir = False
                break
        
        if pode_diminuir:
            metade = len(self.dir.refs) // 2
            if self.dir.refs[:metade] == self.dir.refs[metade:]:
                self.dir.prof_dir -= 1
                self.dir.refs = self.dir.refs[:metade]
                self._tentar_diminuir_diretorio()
                return True
        return False

    # --- Métodos de Impressão ---

    def print_diretorio(self):
        """Imprime o estado atual do diretório conforme especificação."""
        print("\nDiretório")
        print("-" * 20)
        for i, ref in enumerate(self.dir.refs):
            print(f"dir[{i}] = bucket({ref})")
        print(f"Profundidade = {self.dir.prof_dir}")
        print(f"Tamanho atual = {self.dir.obter_tamanho()}")
        print(f"Total de buckets referenciados = {len(set(self.dir.refs))}")
        print("-" * 20)

    def print_buckets(self):
        """Imprime o estado de todos os buckets no arquivo."""
        print("\nBuckets")
        print("-" * 20)
        self.arq_bk.seek(0, os.SEEK_END)
        total_buckets = self.arq_bk.tell() // SIZEOF_BK

        for rrn in range(total_buckets):
            bucket = self._ler_bucket(rrn)
            if not bucket: continue
            if bucket.prof == -1:
                print(f"Bucket {rrn}: Removido")
            else:
                chaves_formatadas = [k for k in bucket.chaves]
                print(f"Bucket {rrn} (Prof={bucket.prof}):")
                print(f"  Contador de chaves = {bucket.cont}")
                print(f"  Chaves: {chaves_formatadas}")
        print("-" * 20)

# =====================================================================================
# BLOCO DE EXECUÇÃO PRINCIPAL
# =====================================================================================
def main():
    """
    Função principal que processa os argumentos da linha de comando.
    """
    if len(sys.argv) < 2:
        print("hint: python programa.py [-e <arquivo_op> | -pd | -pb]")
        return

    if sys.argv[1] == '-e':
        if os.path.exists(ARQUIVO_DIRETORIO):
            os.remove(ARQUIVO_DIRETORIO)
        if os.path.exists(ARQUIVO_BUCKETS):
            os.remove(ARQUIVO_BUCKETS)

    hashing = HashingExtensivel()
    
    try:
        if sys.argv[1] == '-e':
            if len(sys.argv) != 3:
                print("hint: python programa.py -e <arquivo_operacoes.txt>")
                return
            
            nome_arquivo_op = sys.argv[2]
            if not os.path.exists(nome_arquivo_op):
                print(f"Erro: Arquivo de operações '{nome_arquivo_op}' não encontrado.")
                return

            with open(nome_arquivo_op, 'r') as f:
                for linha in f:
                    partes = linha.strip().split()
                    if not partes:
                        continue
                    
                    op = partes[0].lower()
                    chave = int(partes[1])

                    if op == 'i':
                        hashing.op_inserir(chave)
                    elif op == 'r':
                        hashing.op_remover(chave)
                    elif op == 'b':
                        encontrou, rrn, _ = hashing.op_buscar(chave)
                        if encontrou:
                            print(f"> Busca pela chave {chave}: Chave encontrada no bucket {rrn}.")
                        else:
                            print(f"> Busca pela chave {chave}: Chave não encontrada.")
        
        elif sys.argv[1] == '-pd':
            hashing.print_diretorio()

        elif sys.argv[1] == '-pb':
            hashing.print_buckets()
            
        else:
            print(f"Erro: Opção '{sys.argv[1]}' desconhecida.")
            print("hint: python programa.py [-e <arquivo_op> | -pd | -pb]")

    finally:
        hashing.finalizacao()

if __name__ == "__main__":
    main()