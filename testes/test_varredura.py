"""Testes da varredura — sem IA (VARREDURA_FALSA=1). python3 -m unittest discover testes"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import varredura as v  # noqa: E402

DIFF = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1,2 +10,5 @@
 import os
+TOKEN = "ghp_abcdefghijklmnopqrstuvwxyz0123456789"
+subprocess.run(cmd, shell=True)
-velho = 1
+app.run(host="0.0.0.0")
"""


class TestFixa(unittest.TestCase):
    def test_acha_e_numera_linha_nova(self):
        a = v.checagem_fixa(DIFF)
        probs = {(x["linha"], x["problema"]) for x in a}
        self.assertIn((11, "chave/token escrito no código"), probs)
        self.assertIn((12, "shell=True (risco de injeção de comando)"), probs)
        self.assertIn((13, "serviço ouvindo em todas as interfaces (0.0.0.0)"), probs)

    def test_nao_grava_segredo_inteiro(self):
        a = [x for x in v.checagem_fixa(DIFF) if x["gravidade"] == "alta"][0]
        self.assertNotIn("ghp_abcdefghijklmnopqrstuvwxyz0123456789", a["trecho"])

    def test_chave_estilo_stripe(self):
        falsa = "sk_" + "live_" + "DEMO" + "x" * 24  # em pedaços: o GitHub barra chave inteira no código
        d = '+++ b/a.py\n@@ -0,0 +1 @@\n+CHAVE = "' + falsa + '"\n'
        a = v.checagem_fixa(d)
        self.assertTrue(any(x["gravidade"] == "alta" for x in a))
        self.assertTrue(all("DEMOxxxxxxxxxxxxxxxx" not in x["trecho"] for x in a))

    def test_ignora_linha_removida(self):
        d = "+++ b/x.py\n@@ -1 +1 @@\n-subprocess.run(c, shell=True)\n+ok = 1\n"
        self.assertEqual(v.checagem_fixa(d), [])


class TestCodigo(unittest.TestCase):
    def test_filtro_de_arquivos(self):
        self.assertTrue(v.e_codigo("src/app.py"))
        self.assertTrue(v.e_codigo("Dockerfile"))
        self.assertFalse(v.e_codigo("guia/index.html"))
        self.assertFalse(v.e_codigo("node_modules/x/a.js"))
        self.assertFalse(v.e_codigo("dist/app.min.js"))
        self.assertFalse(v.e_codigo("package-lock.json"))


class TestCruzar(unittest.TestCase):
    def a(self, arq, linha, g="media", fonte="codex"):
        return {"arquivo": arq, "linha": linha, "gravidade": g, "problema": "p", "como_corrigir": "", "fonte": fonte}

    def test_mesmo_arquivo_linha_perto_vira_as_duas(self):
        j = v.cruzar([self.a("x.py", 10, "media")], [self.a("x.py", 13, "alta", "claude")])
        self.assertEqual(len(j), 1)
        self.assertEqual(j[0]["confianca"], "alta")
        self.assertEqual(j[0]["gravidade"], "alta")  # fica a mais grave

    def test_longe_ou_outro_arquivo_fica_separado(self):
        j = v.cruzar([self.a("x.py", 10)], [self.a("x.py", 40, fonte="claude"), self.a("y.py", 10, fonte="claude")])
        self.assertEqual(len(j), 3)
        self.assertTrue(all(x["confianca"] == "uma só" for x in j))

    def test_as_duas_vem_primeiro(self):
        j = v.cruzar([self.a("a.py", 1, "alta"), self.a("z.py", 5, "baixa")],
                     [self.a("z.py", 6, "baixa", "claude")])
        self.assertEqual(j[0]["confianca"], "alta")

    def test_normaliza_lixo(self):
        n = v.normaliza([{"arquivo": "b/x.py", "linha": "7", "gravidade": "Média"}, "lixo", {"linha": 3}], "codex")
        self.assertEqual(n, [{"arquivo": "x.py", "linha": 7, "gravidade": "media", "problema": "",
                              "como_corrigir": "", "fonte": "codex"}])


class TestPontaAPonta(unittest.TestCase):
    def test_repo_real_com_ias_falsas(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d) / "app"
            repo.mkdir()
            run = lambda *c: subprocess.run(["git", "-C", str(repo), *c], check=True, capture_output=True)
            run("init", "-q")
            run("config", "user.email", "t@t")
            run("config", "user.name", "t")
            (repo / "app.py").write_text("import os\nos.system(x)\nsubprocess.run(c, shell=True)\n")
            (repo / "guia.html").write_text("<p>oi</p>")
            run("add", ".")
            run("commit", "-qm", "1")
            env = {"VARREDURA_FALSA": "1",
                   "VARREDURA_FALSA_CODEX": json.dumps({"achados": [{"arquivo": "app.py", "linha": 2, "gravidade": "alta", "problema": "os.system"}]}),
                   "VARREDURA_FALSA_CLAUDE": 'texto antes {"achados": [{"arquivo": "app.py", "linha": 3, "gravidade": "alta", "problema": "injeção"}]}'}
            os.environ.update(env)
            try:
                v.main(["--repo", str(repo), "--dias", "3", "--saida", str(Path(d) / "out")])
            finally:
                for k in env:
                    del os.environ[k]
            res = json.loads((Path(d) / "out" / "resultado.json").read_text())
            self.assertEqual(res["repos"][0]["arquivos"], 1)  # o html ficou de fora
            self.assertEqual(res["contagem"]["alta_as_duas"], 1)
            self.assertIn("Graves que as duas IAs acharam:** 1", (Path(d) / "out" / "relatorio.md").read_text())


if __name__ == "__main__":
    unittest.main()
