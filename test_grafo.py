"""Testes da classe Grafo. Rodar na raiz do repositório: python -m unittest -v"""
import tempfile
import unittest
from pathlib import Path

from grafo import Grafo

DADOS = Path(__file__).resolve().parent / "dados"


def triangulo(**opcoes) -> Grafo:
    """Grafo com A, B, C e nenhuma conexão."""
    g = Grafo(**opcoes)
    for nome in "ABC":
        g.adicionar_dispositivo(nome)
    return g


class TestDispositivos(unittest.TestCase):
    def test_adicionar_e_listar(self):
        g = triangulo()
        self.assertEqual(g.dispositivos(), ["A", "B", "C"])

    def test_nome_repetido_ou_vazio(self):
        g = triangulo()
        with self.assertRaises(ValueError):
            g.adicionar_dispositivo("A")
        with self.assertRaises(ValueError):
            g.adicionar_dispositivo("   ")

    def test_remover_inexistente(self):
        with self.assertRaises(ValueError):
            triangulo().remover_dispositivo("Z")

    def test_remover_nao_direcionado_limpa_listas_dos_vizinhos(self):
        g = triangulo()
        g.adicionar_conexao("A", "B")
        g.adicionar_conexao("A", "C")
        self.assertEqual(g.remover_dispositivo("A"), 2)
        self.assertEqual(g.dispositivos(), ["B", "C"])
        self.assertEqual(g.vizinhos("B"), [])
        self.assertEqual(g.vizinhos("C"), [])

    def test_remover_direcionado_limpa_entrada_e_saida(self):
        g = triangulo(direcionado=True)
        g.adicionar_conexao("A", "B")  # sai de A
        g.adicionar_conexao("C", "A")  # entra em A
        self.assertEqual(g.remover_dispositivo("A"), 2)
        self.assertEqual(g.vizinhos("C"), [])
        self.assertEqual(g.numero_conexoes(), 0)


class TestConexoes(unittest.TestCase):
    def test_nao_direcionado_e_simetrico(self):
        g = triangulo()
        g.adicionar_conexao("A", "B")
        self.assertTrue(g.existe_conexao("A", "B"))
        self.assertTrue(g.existe_conexao("B", "A"))
        self.assertEqual(g.numero_conexoes(), 1)
        self.assertEqual(g.numero_arcos(), 2)

    def test_direcionado_e_assimetrico(self):
        g = triangulo(direcionado=True)
        g.adicionar_conexao("A", "B")
        self.assertTrue(g.existe_conexao("A", "B"))
        self.assertFalse(g.existe_conexao("B", "A"))
        self.assertEqual(g.vizinhos("A"), ["B"])
        self.assertEqual(g.antecessores("B"), ["A"])
        self.assertEqual(g.grau("B"), 0)
        self.assertEqual(g.grau_entrada("B"), 1)

    def test_laco_repetida_e_inexistente(self):
        g = triangulo()
        g.adicionar_conexao("A", "B")
        with self.assertRaises(ValueError):
            g.adicionar_conexao("A", "A")
        with self.assertRaises(ValueError):
            g.adicionar_conexao("B", "A")  # mesma aresta, sentido invertido
        with self.assertRaises(ValueError):
            g.adicionar_conexao("A", "Z")

    def test_remover_conexao(self):
        g = triangulo()
        g.adicionar_conexao("A", "B")
        g.remover_conexao("B", "A")
        self.assertFalse(g.existe_conexao("A", "B"))
        with self.assertRaises(ValueError):
            g.remover_conexao("A", "B")

    def test_remover_conexao_direcionada_so_um_sentido(self):
        g = triangulo(direcionado=True)
        g.adicionar_conexao("A", "B")
        g.adicionar_conexao("B", "A")
        g.remover_conexao("A", "B")
        self.assertTrue(g.existe_conexao("B", "A"))
        self.assertFalse(g.existe_conexao("A", "B"))


class TestPeso(unittest.TestCase):
    def test_ponderado_exige_peso_positivo(self):
        g = triangulo(ponderado=True)
        with self.assertRaises(ValueError):
            g.adicionar_conexao("A", "B")
        with self.assertRaises(ValueError):
            g.adicionar_conexao("A", "B", 0)
        with self.assertRaises(ValueError):
            g.adicionar_conexao("A", "B", -3)
        g.adicionar_conexao("A", "B", 2.5)
        self.assertEqual(g.peso("A", "B"), 2.5)
        self.assertEqual(g.peso("B", "A"), 2.5)

    def test_nao_ponderado_recusa_peso(self):
        g = triangulo()
        with self.assertRaises(ValueError):
            g.adicionar_conexao("A", "B", 4)


class TestNumeros(unittest.TestCase):
    def test_densidade(self):
        g = triangulo()
        self.assertEqual(g.densidade(), 0.0)
        g.adicionar_conexao("A", "B")
        g.adicionar_conexao("B", "C")
        g.adicionar_conexao("A", "C")
        self.assertEqual(g.densidade(), 1.0)  # triângulo completo

    def test_densidade_direcionada(self):
        g = triangulo(direcionado=True)
        g.adicionar_conexao("A", "B")
        self.assertAlmostEqual(g.densidade(), 1 / 6)

    def test_isolados(self):
        g = triangulo()
        g.adicionar_conexao("A", "B")
        self.assertEqual(g.isolados(), ["C"])

    def test_isolados_direcionado_conta_entrada(self):
        g = triangulo(direcionado=True)
        g.adicionar_conexao("A", "B")  # B só recebe, mas não está isolado
        self.assertEqual(g.isolados(), ["C"])


class TestMatriz(unittest.TestCase):
    def test_matriz_nao_direcionada_e_simetrica(self):
        g = Grafo.carregar_json(DADOS / "rede_exemplo.json")
        _, m = g.matriz_adjacencia()
        n = len(m)
        for i in range(n):
            for j in range(n):
                self.assertEqual(m[i][j], m[j][i])
            self.assertEqual(m[i][i], 0)

    def test_matriz_bate_com_a_lista(self):
        for arquivo in ("rede_exemplo", "rede_direcionada", "rede_ponderada"):
            g = Grafo.carregar_json(DADOS / f"{arquivo}.json")
            nomes, m = g.matriz_adjacencia()
            nao_zeros = sum(1 for linha in m for v in linha if v)
            self.assertEqual(nao_zeros, g.numero_arcos(), arquivo)
            for i, a in enumerate(nomes):
                for j, b in enumerate(nomes):
                    self.assertEqual(bool(m[i][j]), g.existe_conexao(a, b), (arquivo, a, b))

    def test_matriz_direcionada_nao_e_simetrica(self):
        g = triangulo(direcionado=True)
        g.adicionar_conexao("A", "B")
        _, m = g.matriz_adjacencia()
        self.assertEqual(m[0][1], 1)
        self.assertEqual(m[1][0], 0)

    def test_matriz_ponderada_guarda_peso(self):
        g = Grafo.carregar_json(DADOS / "rede_ponderada.json")
        nomes, m = g.matriz_adjacencia()
        i, j = nomes.index("roteador"), nomes.index("switch-b")
        self.assertEqual(m[i][j], 2)


class TestArquivosDeExemplo(unittest.TestCase):
    def test_rede_exemplo(self):
        g = Grafo.carregar_json(DADOS / "rede_exemplo.json")
        self.assertEqual(g.numero_dispositivos(), 10)
        self.assertEqual(g.numero_conexoes(), 10)
        self.assertEqual(g.isolados(), [])
        self.assertEqual(g.vizinhos("switch-core"),
                         ["roteador", "servidor", "switch-lab1", "switch-lab2"])

    def test_queda_do_switch_isola_os_pcs(self):
        g = Grafo.carregar_json(DADOS / "rede_exemplo.json")
        self.assertEqual(g.remover_dispositivo("switch-lab1"), 4)
        self.assertEqual(g.isolados(), ["pc-01", "pc-02"])

    def test_rede_direcionada(self):
        g = Grafo.carregar_json(DADOS / "rede_direcionada.json")
        self.assertTrue(g.direcionado)
        self.assertEqual(g.vizinhos("banco"), [])
        self.assertEqual(g.antecessores("banco"), ["web-1", "web-2"])
        self.assertEqual(g.numero_conexoes(), 8)

    def test_rede_ponderada(self):
        g = Grafo.carregar_json(DADOS / "rede_ponderada.json")
        self.assertTrue(g.ponderado)
        self.assertEqual(g.peso("switch-a", "pc-ti"), 1.5)
        self.assertEqual(g.rotulo("switch-a", "pc-ti"), "pc-ti (1.5 ms)")


class TestJson(unittest.TestCase):
    def test_ida_e_volta(self):
        for arquivo in ("rede_exemplo", "rede_direcionada", "rede_ponderada"):
            original = Grafo.carregar_json(DADOS / f"{arquivo}.json")
            with tempfile.TemporaryDirectory() as pasta:
                destino = Path(pasta) / "saida.json"
                original.salvar_json(destino)
                copia = Grafo.carregar_json(destino)
            self.assertEqual(copia.para_dict(), original.para_dict(), arquivo)

    def test_json_sem_campo_obrigatorio(self):
        with self.assertRaises(ValueError):
            Grafo.de_dict({"dispositivos": [{"tipo": "switch"}]})


if __name__ == "__main__":
    unittest.main()
