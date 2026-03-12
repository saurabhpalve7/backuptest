import os
import sys
import subprocess
import time
import re
import json
from collections import deque
from threading import Thread
from rich.console import Console, Group
from rich.panel import Panel
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text

def get_latest_test_dir(tests_root):
    if not os.path.exists(tests_root): return None
    candidates = []
    for root, dirs, _ in os.walk(tests_root):
        if os.path.basename(root).startswith("run_"):
            has_tests = any(f.startswith("test_") and f.endswith(".py") for f in os.listdir(root))
            if has_tests: candidates.append((os.path.getmtime(root), root))
    return sorted(candidates, key=lambda x: x[0], reverse=True)[0][1] if candidates else None

def run_agent_live(console, name, cmd, cwd, env, status_text, allow_codes=(0,)):
    start_time = time.time()
    
    process = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    
    log_lines = deque(maxlen=15)
    
    class StatusState:
        def __init__(self, text):
            self.text = text
    state = StatusState(status_text)
    
    def read_output():
        if process.stdout:
            for line in iter(process.stdout.readline, ''):
                if line:
                    clean_line = line.rstrip('\n')
                    log_lines.append(clean_line)
                    
                    # Dynamically update status based on agent logs
                    if "Building Enriched Payload for" in clean_line:
                        match = re.search(r"Building Enriched Payload for (.*?) via", clean_line)
                        if match: state.text = f"Fetching Data from Semantic Mapping Agent for [bold yellow]{match.group(1)}[/bold yellow]"
                    elif "Generating test file for" in clean_line:
                        match = re.search(r"Generating test file for (.*?)\.\.\.", clean_line)
                        if match: state.text = f"Writing Tests for [bold yellow]{match.group(1)}[/bold yellow]"
                    elif "Fetching *new* Enriched Payload from Semantic Mapping Agent for" in clean_line:
                        match = re.search(r"Fetching \*new\* Enriched Payload from Semantic Mapping Agent for (.*?)\.\.\.", clean_line)
                        if match: state.text = f"Fetching new Semantic Mapping for [bold yellow]{match.group(1)}[/bold yellow]"
                    elif "Reflecting on test file for" in clean_line:
                        match = re.search(r"Reflecting on test file for (.*?)\.\.\.", clean_line)
                        if match: state.text = f"Reflecting and rewriting Tests for [bold yellow]{match.group(1)}[/bold yellow]"
                    elif "test session starts" in clean_line:
                        state.text = "Executing Pytest suite across all generated components..."
                    elif "[Tester] Detected" in clean_line:
                        state.text = "Triaging failures and compiling feedback..."
                        
    thread = Thread(target=read_output)
    thread.daemon = True
    thread.start()
    
    def generate_renderable():
        log_text = "\n".join(log_lines)
        if not log_text:
            log_text = "Waiting for agent output..."
            
        return Group(
            Panel(Spinner("dots", text=f"[bold cyan]{state.text}[/bold cyan]"), border_style="cyan"),
            Panel(Text(log_text, style="dim", no_wrap=True, overflow="ellipsis"), title=f"Live Execution Stream: {name}", border_style="dim", height=17)
        )
        
    with Live(generate_renderable(), refresh_per_second=10, console=console) as live:
        while process.poll() is None:
            live.update(generate_renderable())
            time.sleep(0.1)
        live.update(generate_renderable())
        
    duration = time.time() - start_time
    thread.join()
    
    if process.returncode not in allow_codes:
        console.print(f"[bold red]❌ {name} failed after {duration:.1f}s.[/bold red]")
        sys.exit(1)
    else:
        console.print(f"[bold green]✔ {name} finished successfully ({duration:.1f}s)[/bold green]")
        
    return process

def main():
    console = Console()
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    tests_root = os.path.join(repo_root, "tests")
    MAX_RETRIES = 3

    console.print(Panel.fit(
        "[bold cyan]ASPICE SWE.4 Verification Pipeline[/bold cyan]\n"
        "[dim]Automated Generation, Triage, and LLM Feedback Reflection[/dim]", 
        border_style="cyan"
    ))
    
    for cycle in range(1, MAX_RETRIES + 1):
        console.print(f"\n[bold magenta]================CYCLE {cycle} / {MAX_RETRIES}================[/bold magenta]")
        
        # 1. Run Generator
        env = os.environ.copy()
        env["PIPELINE_CYCLE"] = str(cycle)
        
        mode = "Reflection Mode (Fixing previous errors)" if cycle > 1 else "Creating new test suite"
        run_agent_live(
            console, "Generator Agent",
            [sys.executable, "agents/test_case_generator.py"], 
            repo_root, env,
            f"Generator Agent is working... ({mode})",
            allow_codes=(0,)
        )
            
        # 2. Run Tester
        test_result = run_agent_live(
            console, "Tester Agent",
            [sys.executable, "agents/tester.py"],
            repo_root, env,
            "Tester Agent is executing Pytest...",
            allow_codes=(0, 1, 2, 3, 4, 5)
        )
        
        # 3. Check feedback file
        latest_dir = get_latest_test_dir(tests_root)
        if not latest_dir:
            console.print("[bold red]Orchestrator Error: No test directory was created.[/bold red]")
            sys.exit(1)
            
        feedback_file = os.path.join(latest_dir, "test_feedback.json")
        if not os.path.exists(feedback_file):
            console.print(Panel.fit(
                "[bold green]✅ Pipeline Complete![/bold green]\n"
                "Tester concluded with [bold]0[/bold] Test Errors.\n"
                f"Validation results written to: [bold blue]{os.path.join(latest_dir, 'results.md')}[/bold blue]",
                border_style="green"
            ))
            sys.exit(test_result.returncode)
        else:
            console.print(f"\n[bold yellow]⚠️ Cycle {cycle} complete. Feedback file detected! Test Errors exist.[/bold yellow]")
            if cycle == MAX_RETRIES:
                try:
                    with open(feedback_file, "r") as f:
                        err_data = json.load(f)
                    err_count = sum(len(v) for v in err_data.values())
                except Exception:
                    err_count = "Multiple"
                    
                console.print(Panel.fit(
                    f"[bold blue]Testing Pipeline Concluded ({MAX_RETRIES} Cycles)[/bold blue]\n"
                    f"The pipeline has finished its maximum execution cycles.\n"
                    f"[bold yellow]{err_count}[/bold yellow] Test Errors currently remain unresolved.\n"
                    f"Detailed analysis reported in: [bold blue]{os.path.join(latest_dir, 'results.md')}[/bold blue]",
                    border_style="blue"
                ))
                sys.exit(test_result.returncode)
            
            console.print("[dim]Restarting Generator to fix errors based on the feedback...[/dim]")
            time.sleep(1)

if __name__ == "__main__":
    main()
