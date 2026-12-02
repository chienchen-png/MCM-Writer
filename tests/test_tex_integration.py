import shutil
import sys
import tempfile
import unittest
import subprocess
from unittest.mock import patch
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "plugins/mcm-writer"
sys.path.insert(0, str(PACKAGE / "scripts"))
from build_tex import compile_paper

ENGINE = shutil.which("xelatex")


class TeXCommands(unittest.TestCase):
    def test_compilation_uses_bounded_process_tree_capture(self):
        from build_tex import invoke
        with patch("build_tex.run_capture", return_value=subprocess.CompletedProcess(["tex"], 0, "", "")) as capture:
            invoke(["tex", "main.tex"], Path.cwd())
        capture.assert_called_once_with(["tex", "main.tex"], cwd=Path.cwd(), timeout=180)
        with patch("build_tex.run_capture", return_value=subprocess.CompletedProcess(["tex"], 1, "failure", "")):
            with self.assertRaisesRegex(ValueError, "failure"):
                invoke(["tex"], Path.cwd())


@unittest.skipUnless(ENGINE, "XeLaTeX integration requires a local TeX environment")
class TeXIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_default_template_resolves_formula_and_appendices(self):
        shutil.copytree(PACKAGE / "assets/latex", self.root, dirs_exist_ok=True)
        result = compile_paper(self.root / "main.tex", ENGINE)
        self.assertGreater(result.stat().st_size, 1000)
        aux = result.with_suffix(".aux").read_text(encoding="utf8")
        for token in ("附录A", "附录B", "eq:example"):
            self.assertIn(token, aux)

    def test_bibtex_is_run_when_document_requests_it(self):
        main = self.root / "main.tex"
        main.write_text(r"\documentclass{article}\begin{document}Result \cite{demo}.\bibliographystyle{plain}\bibliography{refs}\end{document}", encoding="utf8")
        (self.root / "refs.bib").write_text('@book{demo,author={A. Example},title={Synthetic Example},year={2026},publisher={Example Press}}', encoding="utf8")
        compile_paper(main, ENGINE)
        self.assertIn("Synthetic", main.with_suffix(".bbl").read_text(encoding="utf8"))

    def test_existing_bbl_is_used_when_database_was_not_shipped(self):
        main = self.root / "main.tex"
        main.write_text(r"\documentclass{article}\begin{document}Result \cite{demo}.\bibliographystyle{plain}\bibliography{source-not-shipped-d98}\end{document}", encoding="utf8")
        original = br"\begin{thebibliography}{1}\bibitem{demo}A. Example. Existing result.\end{thebibliography}"
        main.with_suffix(".bbl").write_bytes(original)
        compile_paper(main, ENGINE)
        self.assertEqual(main.with_suffix(".bbl").read_bytes(), original)

    def test_bibliography_in_included_chapter_is_discovered(self):
        main = self.root / "main.tex"
        main.write_text(r"\documentclass{article}\begin{document}Result \cite{demo}.\include{references}\end{document}", encoding="utf8")
        (self.root / "references.tex").write_text(r"\bibliographystyle{plain}\bibliography{refs}", encoding="utf8")
        (self.root / "refs.bib").write_text('@book{demo,author={A. Example},title={Included Example},year={2026},publisher={Example Press}}', encoding="utf8")
        compile_paper(main, ENGINE)
        self.assertIn("Included", main.with_suffix(".bbl").read_text(encoding="utf8"))

    def test_failed_bibliography_preserves_previous_bbl_and_pdf(self):
        main = self.root / "main.tex"
        main.write_text(r"\documentclass{article}\begin{document}Result \cite{demo}.\bibliographystyle{plain}\bibliography{refs}\end{document}", encoding="utf8")
        db = self.root / "refs.bib"
        db.write_text('@book{demo,author={A. Example},title={Valid Example},year={2026},publisher={Example Press}}', encoding="utf8")
        compile_paper(main, ENGINE)
        before = {suffix: main.with_suffix(suffix).read_bytes() for suffix in (".bbl", ".pdf")}
        db.write_text("@book{demo, this is invalid", encoding="utf8")
        with self.assertRaises(ValueError):
            compile_paper(main, ENGINE)
        self.assertEqual({suffix: main.with_suffix(suffix).read_bytes() for suffix in before}, before)

    def test_duplicate_labels_and_missing_figures_fail(self):
        main = self.root / "main.tex"
        main.write_text(r"\documentclass{article}\begin{document}\section{A}\label{dup}\section{B}\label{dup}\end{document}", encoding="utf8")
        with self.assertRaises(ValueError):
            compile_paper(main, ENGINE)
        main.write_text(r"\documentclass{article}\usepackage{graphicx}\begin{document}\includegraphics{missing.pdf}\end{document}", encoding="utf8")
        with self.assertRaises(ValueError):
            compile_paper(main, ENGINE)


if __name__ == "__main__":
    unittest.main()
