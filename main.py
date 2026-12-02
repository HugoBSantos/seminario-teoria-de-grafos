"""Interface de linha de comando do Monitor de Topologia de Rede.

Uso:
    python main.py                      # menu interativo (carrega dados/rede_exemplo.json)
    python main.py --demo               # demonstração roteirizada (ordem da apresentação)
    python main.py --arquivo X.json     # menu interativo com outra rede

Este arquivo só faz entrada e saída. Toda a regra de grafo está em grafo.py.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from grafo import Grafo

PASTA_DADOS = Path(__file__).resolve().parent / "dados"
REDE_PADRAO = PASTA_DADOS / "rede_exemplo.json"
REDE_DIRECIONADA = PASTA_DADOS / "rede_direcionada.json"
REDE_PONDERADA = PASTA_DADOS / "rede_ponderada.json"


# ----------------------------------------------------------------------
# Utilidades de entrada e saída
# ----------------------------------------------------------------------
def ler(prompt: str) -> str:
    return input(prompt).strip()


def ler_numero(prompt: str) -> float:
    texto = ler(prompt).replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        raise ValueError(f"'{texto}' não é um número válido") from None


def titulo(texto: str) -> None:
    print()
    print("=" * 66)
    print(texto)
    print("=" * 66)


def pausa() -> None:
    """Na demo ao vivo, espera o Enter. Sem terminal interativo, segue direto."""
    if sys.stdin.isatty():
        input("\n[Enter para continuar] ")


def formatar_vizinhos(g: Grafo, nome: str) -> str:
    return ", ".join(g.rotulo(nome, v) for v in g.vizinhos(nome)) or "(nenhum)"


# ----------------------------------------------------------------------
# Ações do menu. Cada uma recebe o grafo atual; só carregar devolve outro grafo.
# ----------------------------------------------------------------------
def acao_listar(g: Grafo) -> None:
    if not g.dispositivos():
        print("Nenhum dispositivo cadastrado.")
        return
    for nome in g.dispositivos():
        if g.direcionado:
            graus = f"saída={g.grau(nome)} entrada={g.grau_entrada(nome)}"
        else:
            graus = f"grau={g.grau(nome)}"
        print(f"  {nome:<16} {g.tipo(nome):<14} {graus}")


def acao_cadastrar(g: Grafo) -> None:
    nome = ler("Nome do dispositivo: ")
    tipo = ler("Tipo (roteador, switch, computador...) [dispositivo]: ") or "dispositivo"
    g.adicionar_dispositivo(nome, tipo)
    print(f"Dispositivo '{nome}' cadastrado.")


def acao_remover_dispositivo(g: Grafo) -> None:
    nome = ler("Dispositivo a remover: ")
    removidas = g.remover_dispositivo(nome)
    print(f"'{nome}' removido, junto com {removidas} conexão(ões).")
    print(f"Dispositivos isolados agora: {', '.join(g.isolados()) or 'nenhum'}")


def acao_criar_conexao(g: Grafo) -> None:
    a = ler("Origem: ")
    b = ler("Destino: ")
    peso = ler_numero("Latência (ms): ") if g.ponderado else None
    g.adicionar_conexao(a, b, peso)
    seta = "->" if g.direcionado else "--"
    print(f"Conexão criada: {a} {seta} {b}")


def acao_remover_conexao(g: Grafo) -> None:
    a = ler("Origem: ")
    b = ler("Destino: ")
    g.remover_conexao(a, b)
    print("Conexão removida.")


def acao_vizinhos(g: Grafo) -> None:
    nome = ler("Dispositivo: ")
    if g.direcionado:
        print(f"Saída (para onde '{nome}' aponta): {formatar_vizinhos(g, nome)}")
        print(f"Entrada (quem aponta para '{nome}'): {', '.join(g.antecessores(nome)) or '(nenhum)'}")
    else:
        print(f"Vizinhos de '{nome}': {formatar_vizinhos(g, nome)}  (grau {g.grau(nome)})")


def acao_lista(g: Grafo) -> None:
    print(g.lista_adjacencia())


def acao_matriz(g: Grafo) -> None:
    print(g.matriz_str())


def acao_estatisticas(g: Grafo) -> None:
    print(g.estatisticas())


def acao_carregar(g: Grafo) -> Grafo:
    arquivos = sorted(p.name for p in PASTA_DADOS.glob("*.json"))
    print("Arquivos em dados/: " + ", ".join(arquivos))
    entrada = ler(f"Arquivo [{REDE_PADRAO.name}]: ") or REDE_PADRAO.name
    caminho = Path(entrada)
    if not caminho.exists():
        caminho = PASTA_DADOS / entrada
    novo = Grafo.carregar_json(caminho)
    print(f"Carregada: {novo.nome} ({novo.tipo_grafo()}), "
          f"{novo.numero_dispositivos()} dispositivos, {novo.numero_conexoes()} conexões.")
    return novo


def acao_salvar(g: Grafo) -> None:
    entrada = ler("Salvar como [dados/minha_rede.json]: ") or "dados/minha_rede.json"
    g.salvar_json(entrada)
    print(f"Rede salva em {entrada}.")


MENU = {
    "1": ("Listar dispositivos", acao_listar),
    "2": ("Cadastrar dispositivo", acao_cadastrar),
    "3": ("Remover dispositivo", acao_remover_dispositivo),
    "4": ("Criar conexão", acao_criar_conexao),
    "5": ("Remover conexão", acao_remover_conexao),
    "6": ("Consultar vizinhos", acao_vizinhos),
    "7": ("Mostrar lista de adjacência", acao_lista),
    "8": ("Mostrar matriz de adjacência", acao_matriz),
    "9": ("Estatísticas da rede", acao_estatisticas),
    "10": ("Carregar rede de um arquivo JSON", acao_carregar),
    "11": ("Salvar rede em JSON", acao_salvar),
}


def menu(g: Grafo) -> None:
    while True:
        print()
        print("-" * 66)
        print(f"{g.nome} [{g.tipo_grafo()}]  "
              f"V={g.numero_dispositivos()}  E={g.numero_conexoes()}")
        for codigo, (rotulo, _) in MENU.items():
            print(f"  {codigo:>2}) {rotulo}")
        print("   0) Sair")
        opcao = ler("Opção: ")
        if opcao == "0":
            return
        if opcao not in MENU:
            print("Opção inválida.")
            continue
        try:
            novo = MENU[opcao][1](g)
        except (ValueError, OSError) as erro:  # JSON inválido também é ValueError
            print(f"Erro: {erro}")
        else:
            if novo is not None:
                g = novo


# ----------------------------------------------------------------------
# Demonstração roteirizada (segue o roteiro da apresentação)
# ----------------------------------------------------------------------
def demo() -> None:
    titulo("1. Rede de exemplo: grafo NÃO direcionado e NÃO ponderado")
    g = Grafo.carregar_json(REDE_PADRAO)
    print(f"{g.nome}\n")
    print("Lista de adjacência (estrutura principal):")
    print(g.lista_adjacencia())
    print("\nLeitura: cada cabo aparece nas duas listas (a-b e b-a), "
          "porque o grafo é não direcionado.")
    print("Todo cabo tem latência, mas este modelo deixa o peso de fora: para saber quem "
          "está ligado a quem, basta saber se a conexão existe.")
    pausa()

    titulo("2. A mesma rede como matriz de adjacência (gerada a partir da lista)")
    print(g.matriz_str())
    print()
    print(g.estatisticas())
    print("\nLeitura: a matriz é simétrica e quase toda zerada. "
          "Rede esparsa: a lista guarda só o que existe.")
    pausa()

    titulo("3. Consultar vizinhos de 'switch-core'")
    print(f"Vizinhos: {formatar_vizinhos(g, 'switch-core')}")
    print(f"Grau: {g.grau('switch-core')}")
    print("\nLeitura: na lista, os vizinhos saem em O(grau). Na matriz seria preciso "
          "percorrer uma linha inteira, O(V).")
    pausa()

    titulo("4. Remover 'switch-lab1' (falha de equipamento)")
    removidas = g.remover_dispositivo("switch-lab1")
    print(f"Conexões removidas junto: {removidas}")
    print(f"Dispositivos isolados: {', '.join(g.isolados()) or 'nenhum'}\n")
    print(g.lista_adjacencia())
    print("\nLeitura: pc-01 e pc-02 só se ligavam a esse switch, então ficaram com grau 0. "
          "O resto da rede continua conectado porque switch-lab2 tem ligação direta com "
          "switch-core; o enlace redundante switch-lab1 -- switch-lab2 se perdeu com o switch.")
    pausa()

    titulo("5. Variação DIRECIONADA: fluxo de requisições de um serviço web")
    d = Grafo.carregar_json(REDE_DIRECIONADA)
    print(d.lista_adjacencia())
    print(f"\nSaída de 'web-1':   {formatar_vizinhos(d, 'web-1')}")
    print(f"Entrada de 'web-1': {', '.join(d.antecessores('web-1'))}")
    print(f"Saída de 'banco':   {formatar_vizinhos(d, 'banco')}")
    print(f"Entrada de 'banco': {', '.join(d.antecessores('banco'))}\n")
    print(d.matriz_str())
    print("\nLeitura: a matriz deixa de ser simétrica. 'banco' só recebe (grau de saída 0) "
          "e achar quem aponta para ele exige varrer todas as listas.")
    pausa()

    titulo("6. Variação PONDERADA: latência (ms) em cada enlace")
    p = Grafo.carregar_json(REDE_PONDERADA)
    print(p.lista_adjacencia())
    print()
    print(p.matriz_str())
    print(f"\nLatência roteador -- switch-b: {p.peso('roteador', 'switch-b'):g} ms")
    print("\nLeitura: a matriz guarda o peso no lugar do 1; o 0 continua significando "
          "'sem conexão' (por isso o peso precisa ser positivo). A latência entra no "
          "modelo quando a pergunta envolve tempo, como comparar o atraso de dois caminhos.")
    pausa()

    titulo("7. Validações do grafo simples")
    for descricao, tentativa in [
        ("laço roteador -- roteador", lambda: p.adicionar_conexao("roteador", "roteador", 1)),
        ("conexão repetida roteador -- switch-a", lambda: p.adicionar_conexao("roteador", "switch-a", 1)),
        ("peso ausente em rede ponderada", lambda: p.adicionar_conexao("nas", "pc-ti")),
        ("dispositivo inexistente", lambda: p.adicionar_conexao("nas", "fantasma", 1)),
    ]:
        try:
            tentativa()
        except ValueError as erro:
            print(f"  {descricao}: recusado ({erro})")
    print("\nFim da demonstração.")


# ----------------------------------------------------------------------
def main() -> None:
    # Evita erro de acentuação em terminais Windows com codificação antiga.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    parser = argparse.ArgumentParser(description="Monitor de topologia de rede (grafos)")
    parser.add_argument("--demo", action="store_true", help="executa a demonstração roteirizada")
    parser.add_argument("--arquivo", default=str(REDE_PADRAO), help="rede JSON a carregar")
    args = parser.parse_args()

    try:
        if args.demo:
            demo()
        else:
            menu(Grafo.carregar_json(args.arquivo))
    except (EOFError, KeyboardInterrupt):
        print("\nEncerrado.")
    except (ValueError, OSError) as erro:
        sys.exit(f"Erro ao iniciar: {erro}")


if __name__ == "__main__":
    main()
