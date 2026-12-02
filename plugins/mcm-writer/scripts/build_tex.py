"""Compile a manuscript, resolve bibliography when needed and check the final log."""
import argparse
import re
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from file_ops import atomic_write, file_lock
from process_ops import run_capture, configure_stdio


def log_issues(log):
    patterns = (
        r"undefined (?:references|citations)",
        r"(?:Citation|Reference).*undefined",
        r"multiply.defined",
        r"Rerun to get cross-references right",
        r"Label\(s\) may have changed",
        r"Please\s+(?:\(re\))?run\s+(?:Biber|BibTeX|LaTeX)",
        r"Please rerun LaTeX",
    )
    return [line for line in log.splitlines() if any(re.search(p, line, re.I) for p in patterns)]


def invoke(command, directory):
    result = run_capture(command, cwd=directory, timeout=180)
    if result.returncode:
        output = result.stdout + result.stderr
        raise ValueError(f"命令失败 {Path(command[0]).name}\n{output[-2000:]}")


def bibliography_databases(main, bib_program):
    if bib_program == "biber":
        return [node.text.strip() for node in ET.parse(main.with_suffix(".bcf")).iter()
                if node.tag.split("}")[-1] == "datasource" and node.text]
    seen = set()
    stack = [main.with_suffix(".aux")]
    databases = []
    while stack:
        path = stack.pop().resolve()
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        body = path.read_text(encoding="utf8", errors="replace")
        for group in re.findall(r"\\bibdata\{([^}]+)\}", body):
            databases.extend(name.strip() for name in group.split(","))
        stack.extend(main.parent / name for name in re.findall(r"\\@input\{([^}]+)\}", body))
    return list(dict.fromkeys(databases))


def database_available(name, main, engine):
    file = name if name.endswith(".bib") else name + ".bib"
    if (main.parent / file).is_file():
        return True
    finder = shutil.which("kpsewhich", path=str(Path(engine).parent)) or shutil.which("kpsewhich")
    if not finder:
        return False
    result = run_capture([finder, file], cwd=main.parent, timeout=20)
    return result.returncode == 0 and bool(result.stdout.strip())


def compile_paper(main, executable):
    main = main.resolve(strict=True)
    if main.suffix.lower() != ".tex":
        raise ValueError("请提供 .tex 主文件")
    with file_lock(main):
        previous = {main.with_suffix(suffix): main.with_suffix(suffix).read_bytes()
                    if main.with_suffix(suffix).is_file() else None for suffix in (".pdf", ".bbl")}
        try:
            return compile_locked(main, executable)
        except Exception:
            for path, data in previous.items():
                if data is None:
                    path.unlink(missing_ok=True)
                elif not path.exists() or path.read_bytes() != data:
                    atomic_write(path, data)
            raise


def compile_locked(main, executable):
    engine = shutil.which(executable)
    if not engine:
        raise ValueError("找不到 XeLaTeX，可通过 --engine 指定可执行程序路径")
    started = time.time_ns()
    bibliography_done = False
    for attempt in range(4):
        invoke([engine, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error",
                "-file-line-error", main.name], main.parent)
        log = main.with_suffix(".log").read_text(encoding="utf8", errors="replace")
        bib_program = None
        if main.with_suffix(".bcf").is_file() and "Package: biblatex" in log:
            bib_program = "biber"
        elif bibliography_databases(main, "bibtex"):
            bib_program = "bibtex"
        if bib_program and not bibliography_done:
            bibliography_done = True
            databases = bibliography_databases(main, bib_program)
            missing = [name for name in databases if not database_available(name, main, engine)]
            if missing and not main.with_suffix(".bbl").is_file():
                raise ValueError("缺少书目数据库 " + ", ".join(missing))
            if not missing:
                command = shutil.which(bib_program, path=str(Path(engine).parent)) or shutil.which(bib_program)
                if not command:
                    raise ValueError(f"本论文需要 {bib_program}，请安装该程序或将其加入 PATH")
                invoke([command, main.stem], main.parent)
                continue
        issues = log_issues(log)
        if attempt >= 1 and not issues:
            break
    else:
        raise ValueError(f"引用尚未解析完成，请检查 {main.with_suffix('.log')}\n" + "\n".join(issues))
    pdf = main.with_suffix(".pdf")
    if not pdf.is_file() or not pdf.stat().st_size or pdf.stat().st_mtime_ns < started:
        raise ValueError("本次编译未生成新的非空 PDF")
    return pdf


if __name__ == "__main__":
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("main", type=Path)
    parser.add_argument("--engine", default="xelatex")
    args = parser.parse_args()
    try:
        print(compile_paper(args.main, args.engine))
    except (ValueError, OSError, ET.ParseError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, str(exc) + "\n")
