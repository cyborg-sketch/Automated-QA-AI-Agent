import time
import os
import json
import subprocess
import webbrowser
from huggingface_hub import InferenceClient

# ---------------- CONFIG ----------------
HF_TOKEN = ""
TARGET_DIR = "/home/faiyazbinhashem/my-projects/selenium-test-app/src"
BASE_URL = "http://localhost:4200"  # This is the URL the AI MUST use
MODEL_ID = "Qwen/Qwen2.5-Coder-32B-Instruct"
TEST_PLAN_FILE = "ai_test_plan.json"
REPORT_DIR = "qa_reports"
HUMAN_DELAY = 2

client = InferenceClient(token=HF_TOKEN)

# ---------------- CORE AI HELPERS ----------------

def ask_ai(prompt):
  try:
    response = client.chat_completion(
      model=MODEL_ID,
      messages=[{"role": "user", "content": prompt}],
      max_tokens=3000,
      temperature=0.1
    )
    return response.choices[0].message.content
  except Exception as e:
    print(f"⚠️ API Error: {e}")
    return ""

def clean_code(text):
  if "```" in text:
    parts = text.split("```")
    for part in parts:
      p = part.strip()
      if any(p.startswith(lang) for lang in ["python", "html", "json"]):
        return p.split("\n", 1)[1].rsplit("\n", 1)[0].strip() if "\n" in p else p
      if "import " in p or "{" in p or "<" in p:
        return p
  return text.strip()

class ModularQAAgent:
  def __init__(self):
    self.project_context = ""
    if not os.path.exists(REPORT_DIR):
      os.makedirs(REPORT_DIR)

  def scan_project(self):
    """Phase 1: Deep scan and categorized Test Plan generation."""
    print("\n🔍 Scanning project files...")
    context = []
    for root, _, files in os.walk(TARGET_DIR):
      for file in files:
        if file.endswith((".html", ".ts")) and "node_modules" not in root:
          with open(os.path.join(root, file), "r", encoding="utf-8") as f:
            context.append(f"--- FILE: {file} ---\n{f.read()}")
    self.project_context = "\n".join(context)

    print("🧠 AI is categorizing test cases into modules...")
    prompt = f"""
        Analyze these Angular files. Return a valid JSON object grouped by 'modules' (e.g., Login, Dashboard, Profile).
        Each module should contain its relevant test cases.
        Format:
        {{
          "modules": [
            {{
              "module_name": "Login",
              "test_cases": [{{"id": "TC1", "desc": "Valid Login"}}]
            }}
          ]
        }}
        Context: {self.project_context}
        """
    plan_raw = clean_code(ask_ai(prompt))
    with open(TEST_PLAN_FILE, "w") as f:
      f.write(plan_raw)
    print(f"📋 Categorized Test Plan generated: {TEST_PLAN_FILE}")

  def mutate_project(self):
    """Phase 2: Surgical ID Injection."""
    print("\n🧬 Starting Surgical Mutation...")
    for root, _, files in os.walk(TARGET_DIR):
      for file in files:
        if file.endswith(".html"):
          path = os.path.join(root, file)
          comp_name = os.path.basename(os.path.dirname(path))
          with open(path, "r", encoding="utf-8") as f:
            html = f.read()
          prompt = f"Add 'id' attributes prefixed with '{comp_name}-' to interactive tags only. Return ONLY HTML:\n{html}"
          mutated = clean_code(ask_ai(prompt))
          if mutated and "<" in mutated:
            with open(path, "w") as f: f.write(mutated)
            print(f"  ✅ Updated: {file}")

  def run_modular_execution(self):
    """Phase 3: User picks a module to generate and run."""
    if not os.path.exists(TEST_PLAN_FILE):
      print("❌ Run 'Scan' first.")
      return

    with open(TEST_PLAN_FILE, "r") as f:
      plan = json.load(f)

    print("\n📦 Available Test Modules:")
    for idx, mod in enumerate(plan['modules']):
      print(f"{idx + 1}. {mod['module_name']} ({len(mod['test_cases'])} tests)")

    user_input = input("\nSelect module number: ")
    if not user_input: return
    choice = int(user_input) - 1
    selected_mod = plan['modules'][choice]
    mod_name = selected_mod['module_name'].lower().replace(" ", "_")

    print(f"🚀 Generating script for: {selected_mod['module_name']}...")

    # KEY FIX: Strictly defining the BASE_URL in the prompt
    prompt = f"""
        Write a Python PyTest Selenium script for the {selected_mod['module_name']} module.

       STRICT RULES:
        1. BASE_URL = "{BASE_URL}"
        2. PRE-CONDITION: If this module is NOT 'Login', the 'setup' fixture MUST:
           - Navigate to BASE_URL.

        CRITICAL FIX FOR LOGIN STATE:
        1. If the module is NOT 'Login', the 'setup' fixture MUST:
           - Go to {BASE_URL}
           - Find 'login-email-input' and type 'admin'.
           - Find 'login-password-input' and type '1234'.
           - Click 'login-submit-btn'.
           - MUST USE WebDriverWait to wait for the URL to change to '/dashboard' or for a dashboard element to appear.
        2. DO NOT just check page_source immediately.
        3. Use 'time.sleep(2)' between steps so I can watch.
           - Log in using 'admin' / '1234' (find the correct IDs in context).
           - Wait for the Dashboard to load BEFORE starting tests.
        3. Use ONLY By.ID.
        4. Use 'time.sleep({HUMAN_DELAY})' after actions.

        Test Cases: {json.dumps(selected_mod['test_cases'])}
        Context: {self.project_context}
        """
    script = clean_code(ask_ai(prompt))
    script_path = f"test_{mod_name}.py"
    report_path = os.path.join(REPORT_DIR, f"report_{mod_name}.html")

    with open(script_path, "w") as f:
      f.write(script)

    print(f"🧪 Executing {mod_name} suite...")
    subprocess.run(["pytest", script_path, "-v", f"--html={report_path}", "--self-contained-html"])
    webbrowser.open(f"file://{os.path.abspath(report_path)}")

# ----------------- CLI -----------------

if __name__ == "__main__":
  agent = ModularQAAgent()
  while True:
    print("\n--- MODULAR AI QA COMMAND CENTER ---")
    print("1. [SCAN] Discovery & Categorize Plan")
    print("2. [MUTATE] Prepare IDs")
    print("3. [RUN] Select & Execute Module")
    print("4. Exit")
    cmd = input("\nChoice: ")
    if cmd == "1": agent.scan_project()
    elif cmd == "2": agent.mutate_project()
    elif cmd == "3": agent.run_modular_execution()
    elif cmd == "4": break
