"""Grafo por lista de adjacência: núcleo do Monitor de Topologia de Rede.

Modelo: dispositivo = vértice; conexão (enlace/cabo) = aresta.

Variações escolhidas na criação do grafo:
  - direcionado: a aresta (a, b) vale somente de a para b.
  - ponderado:   cada aresta carrega um peso positivo (aqui: latência em ms).

O grafo é simples: não aceita laços (a, a) nem arestas paralelas.
Nenhuma biblioteca de grafos é usada: a estrutura é implementada aqui.
"""
from __future__ import annotations

import json
from pathlib import Path


class Grafo:
    def __init__(
        self,
        direcionado: bool = False,
        ponderado: bool = False,
        nome: str = "Rede",
    ) -> None:
        self.direcionado = direcionado
        self.ponderado = ponderado
        self.nome = nome
        # Lista de adjacência: dispositivo -> {vizinho: peso}.
        # Em grafo não ponderado o peso é sempre 1.0 (só marca que a aresta existe).
        self._adj: dict[str, dict[str, float]] = {}
        # Tipo de cada dispositivo (roteador, switch...). É metadado: não faz parte do grafo.
        self._tipo: dict[str, str] = {}

    # ------------------------------------------------------------------
    # Dispositivos (vértices)
    # ------------------------------------------------------------------
    def adicionar_dispositivo(self, nome: str, tipo: str = "dispositivo") -> None:
        """Adiciona um vértice sem conexões. O(1)."""
        nome = nome.strip()
        if not nome:
            raise ValueError("o nome do dispositivo não pode ser vazio")
        if nome in self._adj:
            raise ValueError(f"o dispositivo '{nome}' já existe")
        self._adj[nome] = {}
        self._tipo[nome] = tipo.strip() or "dispositivo"

    def remover_dispositivo(self, nome: str) -> int:
        """Remove o vértice e todas as arestas ligadas a ele.

        Retorna quantas conexões foram removidas.
        Não direcionado: basta olhar os vizinhos dele (a aresta é simétrica) -> O(grau).
        Direcionado: não sabemos quem aponta para ele, então varremos todas as listas -> O(V).
        """
        self._exigir(nome)
        removidas = len(self._adj[nome])  # arestas que saem de 'nome'
        if self.direcionado:
            for viz in self._adj.values():
                if nome in viz:
                    del viz[nome]
                    removidas += 1  # aresta que entrava em 'nome'
        else:
            for outro in self._adj[nome]:
                del self._adj[outro][nome]
        del self._adj[nome]
        del self._tipo[nome]
        return removidas

    # ------------------------------------------------------------------
    # Conexões (arestas)
    # ------------------------------------------------------------------
    def adicionar_conexao(self, a: str, b: str, peso: float | None = None) -> None:
        """Cria a conexão a-b (ou a->b se direcionado). O(1) médio."""
        self._exigir(a)
        self._exigir(b)
        if a == b:
            raise ValueError("laço não permitido: um dispositivo não se conecta a si mesmo")
        if b in self._adj[a]:
            raise ValueError(f"a conexão entre '{a}' e '{b}' já existe")
        valor = self._validar_peso(peso)
        self._adj[a][b] = valor
        if not self.direcionado:
            self._adj[b][a] = valor  # não direcionado: guardamos nos dois sentidos

    def remover_conexao(self, a: str, b: str) -> None:
        """Remove a conexão a-b (ou a->b se direcionado). O(1) médio."""
        self._exigir(a)
        self._exigir(b)
        if b not in self._adj[a]:
            raise ValueError(f"não existe conexão de '{a}' para '{b}'")
        del self._adj[a][b]
        if not self.direcionado:
            del self._adj[b][a]

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def existe_conexao(self, a: str, b: str) -> bool:
        """Existe aresta de a para b? O(1) médio."""
        self._exigir(a)
        self._exigir(b)
        return b in self._adj[a]

    def vizinhos(self, nome: str) -> list[str]:
        """Vizinhos de 'nome' (no direcionado: para onde ele aponta).

        A estrutura entrega os vizinhos em O(grau); a ordenação é só para exibir
        sempre na mesma ordem (custo extra O(grau log grau)).
        """
        self._exigir(nome)
        return sorted(self._adj[nome])

    def antecessores(self, nome: str) -> list[str]:
        """Quem aponta para 'nome'. No não direcionado é igual a vizinhos().

        No direcionado precisa varrer todas as listas: O(V). Esse é o preço de
        guardar só os arcos de saída.
        """
        self._exigir(nome)
        if not self.direcionado:
            return self.vizinhos(nome)
        return sorted(a for a, viz in self._adj.items() if nome in viz)

    def peso(self, a: str, b: str) -> float:
        """Peso (latência) da conexão de a para b."""
        self._exigir(a)
        self._exigir(b)
        if b not in self._adj[a]:
            raise ValueError(f"não existe conexão de '{a}' para '{b}'")
        return self._adj[a][b]

    def grau(self, nome: str) -> int:
        """Grau (não direcionado) ou grau de saída (direcionado)."""
        self._exigir(nome)
        return len(self._adj[nome])

    def grau_entrada(self, nome: str) -> int:
        """Grau de entrada. No não direcionado é igual ao grau."""
        return len(self.antecessores(nome))

    def dispositivos(self) -> list[str]:
        return sorted(self._adj)

    def tipo(self, nome: str) -> str:
        self._exigir(nome)
        return self._tipo[nome]

    def conexoes(self) -> list[tuple[str, str, float]]:
        """Todas as conexões como (origem, destino, peso). Não direcionado: cada uma uma vez."""
        resultado = []
        for a in sorted(self._adj):
            for b in sorted(self._adj[a]):
                if self.direcionado or a < b:
                    resultado.append((a, b, self._adj[a][b]))
        return resultado

    def isolados(self) -> list[str]:
        """Dispositivos sem nenhuma conexão (nem entrando, nem saindo). O(V + E)."""
        com_conexao = set()
        for a, viz in self._adj.items():
            if viz:
                com_conexao.add(a)
                com_conexao.update(viz)
        return sorted(set(self._adj) - com_conexao)

    # ------------------------------------------------------------------
    # Números do grafo
    # ------------------------------------------------------------------
    def numero_dispositivos(self) -> int:
        return len(self._adj)

    def numero_arcos(self) -> int:
        """Entradas guardadas nas listas. Aresta não direcionada conta 2 (a->b e b->a)."""
        return sum(len(viz) for viz in self._adj.values())

    def numero_conexoes(self) -> int:
        arcos = self.numero_arcos()
        return arcos if self.direcionado else arcos // 2

    def densidade(self) -> float:
        """Fração das conexões possíveis que existem (0 a 1).

        Vale arcos / (V * (V - 1)) nos dois casos: no não direcionado os arcos já são 2E.
        """
        n = self.numero_dispositivos()
        if n < 2:
            return 0.0
        return self.numero_arcos() / (n * (n - 1))

    def tipo_grafo(self) -> str:
        direcao = "direcionado" if self.direcionado else "não direcionado"
        pesos = "ponderado" if self.ponderado else "não ponderado"
        return f"{direcao}, {pesos}"

    # ------------------------------------------------------------------
    # Representações
    # ------------------------------------------------------------------
    def rotulo(self, a: str, b: str) -> str:
        """Vizinho b como aparece na saída: com a latência se a rede for ponderada."""
        if self.ponderado:
            return f"{b} ({self._adj[a][b]:g} ms)"
        return b

    def lista_adjacencia(self) -> str:
        """Texto da lista de adjacência: uma linha por dispositivo."""
        nomes = self.dispositivos()
        if not nomes:
            return "(rede vazia)"
        largura = max(len(n) for n in nomes)
        linhas = []
        for a in nomes:
            itens = [self.rotulo(a, b) for b in sorted(self._adj[a])]
            conteudo = ", ".join(itens) if itens else "(sem conexões)"
            linhas.append(f"{a:<{largura}} -> {conteudo}")
        return "\n".join(linhas)

    def matriz_adjacencia(self) -> tuple[list[str], list[list[float]]]:
        """Gera a matriz a partir da lista. O(V^2) para alocar + O(E) para preencher.

        Posição [i][j] = peso da conexão do dispositivo i para o j (0 = sem conexão).
        Em grafo não ponderado o valor é 1, então a matriz fica só com 0 e 1.
        """
        nomes = self.dispositivos()
        indice = {nome: i for i, nome in enumerate(nomes)}  # nome -> linha/coluna
        n = len(nomes)
        matriz = [[0.0] * n for _ in range(n)]
        for a, viz in self._adj.items():
            for b, peso in viz.items():
                matriz[indice[a]][indice[b]] = peso
        return nomes, matriz

    def matriz_str(self) -> str:
        """Texto da matriz. As colunas são identificadas pelo índice das linhas."""
        nomes, matriz = self.matriz_adjacencia()
        if not nomes:
            return "(rede vazia)"
        celulas = [[f"{v:g}" for v in linha] for linha in matriz]
        digitos = len(str(len(nomes) - 1))
        larg = max(digitos, max(len(c) for linha in celulas for c in linha))
        rotulos = [f"{i:>{digitos}} {nome}" for i, nome in enumerate(nomes)]
        larg_rotulo = max(len(r) for r in rotulos)
        cabecalho = " " * larg_rotulo + "  " + " ".join(f"{i:>{larg}}" for i in range(len(nomes)))
        linhas = [cabecalho]
        for rotulo, linha in zip(rotulos, celulas):
            linhas.append(f"{rotulo:<{larg_rotulo}}  " + " ".join(f"{c:>{larg}}" for c in linha))
        return "\n".join(linhas)

    def estatisticas(self) -> str:
        """Resumo da rede, incluindo o custo de armazenamento lista x matriz."""
        n = self.numero_dispositivos()
        arcos = self.numero_arcos()
        celulas = n * n
        zeros = celulas - arcos
        isolados = ", ".join(self.isolados()) or "nenhum"
        pct_zeros = (zeros / celulas * 100) if celulas else 0.0
        return "\n".join([
            f"Rede: {self.nome}",
            f"Tipo de grafo: {self.tipo_grafo()}",
            f"Dispositivos (V): {n}",
            f"Conexões (E): {self.numero_conexoes()}",
            f"Densidade: {self.densidade() * 100:.1f}%",
            f"Dispositivos isolados: {isolados}",
            f"Armazenamento na lista:  {n + arcos} entradas (V + {arcos} arcos)",
            f"Armazenamento na matriz: {celulas} células (V x V), {zeros} zeradas ({pct_zeros:.1f}%)",
        ])

    # ------------------------------------------------------------------
    # Arquivo JSON
    # ------------------------------------------------------------------
    def para_dict(self) -> dict:
        conexoes = []
        for a, b, peso in self.conexoes():
            item: dict = {"origem": a, "destino": b}
            if self.ponderado:
                item["peso"] = peso
            conexoes.append(item)
        return {
            "nome": self.nome,
            "direcionado": self.direcionado,
            "ponderado": self.ponderado,
            "dispositivos": [{"nome": n, "tipo": self._tipo[n]} for n in self.dispositivos()],
            "conexoes": conexoes,
        }

    @classmethod
    def de_dict(cls, dados: dict) -> Grafo:
        try:
            grafo = cls(
                direcionado=bool(dados.get("direcionado", False)),
                ponderado=bool(dados.get("ponderado", False)),
                nome=dados.get("nome", "Rede"),
            )
            for d in dados.get("dispositivos", []):
                grafo.adicionar_dispositivo(d["nome"], d.get("tipo", "dispositivo"))
            for c in dados.get("conexoes", []):
                grafo.adicionar_conexao(c["origem"], c["destino"], c.get("peso"))
        except KeyError as erro:
            raise ValueError(f"JSON inválido: campo {erro} ausente") from erro
        return grafo

    def salvar_json(self, caminho: str | Path) -> None:
        texto = json.dumps(self.para_dict(), ensure_ascii=False, indent=2)
        Path(caminho).write_text(texto + "\n", encoding="utf-8")

    @classmethod
    def carregar_json(cls, caminho: str | Path) -> Grafo:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
        return cls.de_dict(dados)

    # ------------------------------------------------------------------
    # Auxiliares internos
    # ------------------------------------------------------------------
    def _exigir(self, nome: str) -> None:
        if nome not in self._adj:
            raise ValueError(f"dispositivo '{nome}' não encontrado")

    def _validar_peso(self, peso: float | None) -> float:
        if not self.ponderado:
            if peso is not None:
                raise ValueError("esta rede não é ponderada: não informe peso")
            return 1.0
        if peso is None:
            raise ValueError("informe o peso (latência em ms) da conexão")
        if peso <= 0:
            raise ValueError("o peso deve ser positivo")
        return float(peso)
