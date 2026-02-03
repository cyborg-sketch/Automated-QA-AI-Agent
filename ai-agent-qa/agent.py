import time
import os
import sys
import subprocess
import webbrowser
from huggingface_hub import InferenceClient
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# ---------------- CONFIG ----------------
HF_TOKEN = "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"
TARGET_DIR = "/home/faiyazbinhashem/my-projects/selenium-test-app/src"
BASE_URL = "http://localhost:4200"
MODEL_ID = "Qwen/Qwen2.5-Coder-32B-Instruct"
GENERATED_TEST_FILE = "test_suite_generated.py"
REPORT_FILE = "qa_report.html"
HUMAN_DELAY_SECONDS = 10

client = InferenceClient(token=HF_TOKEN)

# ---------------- HELPERS ----------------

def clean_ai_output(text: str) -> str:
  text = text.strip()
  if "```" in text:
    parts = text.split("```")
    for part in parts:
      p = part.strip()
      if p.startswith("python") or p.startswith("html"):
        return p.replace("python", "", 1).replace("html", "", 1).strip()
      if "import " in p or "<" in p:
        return p
  return text

class SurgicalAgent(FileSystemEventHandler):
  def __init__(self):
    super().__init__()
    self.processing_files = set()
    self.initialize_project()

  def ask_ai(self, prompt):
    try:
      response = client.chat_completion(
        model=MODEL_ID,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=3000,
        temperature=0.0 # Set to 0 for maximum strictness/reproducibility
      )
      return response.choices[0].message.content
    except Exception as e:
      print(f"⚠️ API Error: {e}")
      return ""

  def initialize_project(self):
    print("🔍 Initializing: Adding IDs only (Surgical Mode)...")
    for root, _, files in os.walk(TARGET_DIR):
      for file in files:
        if file.endswith(".html"):
          full_path = os.path.join(root, file)
          comp_name = os.path.basename(os.path.dirname(full_path))
          self.mutate_source_code(full_path, comp_name)

  def on_modified(self, event):
    if event.is_directory or any(x in event.src_path for x in ["node_modules", "agent-env"]):
      return
    if event.src_path in self.processing_files:
      return
    if event.src_path.endswith((".html", ".ts")):
      comp_name = os.path.basename(os.path.dirname(event.src_path))
      self.autonomous_workflow(event.src_path, comp_name)

  def mutate_source_code(self, file_path, comp_name):
    self.processing_files.add(file_path)
    try:
      with open(file_path, "r", encoding="utf-8") as f:
        original_html = f.read()

      # STERN INSTRUCTIONS TO PREVENT EXTRA CODE
      prompt = f"""
            Task: Add unique 'id' attributes to existing HTML tags.

            STRICT PROHIBITIONS:
            1. DO NOT add any new HTML tags (no extra divs, spans, or buttons).
            2. DO NOT change existing text content or Angular bindings.
            3. DO NOT remove any existing attributes.
            4. ONLY add 'id' attributes prefixed with '{comp_name}-' to interactive elements.

            Return ONLY the updated HTML. If no changes are needed, return the original HTML exactly.

            ORIGINAL HTML:
            {original_html}
            """

      mutated_html = clean_ai_output(self.ask_ai(prompt))

      # Validation: Only write if the AI didn't hallucinate "I updated the code for you" text
      if mutated_html and "<" in mutated_html and len(mutated_html) >= len(original_html):
        with open(file_path, "w", encoding="utf-8") as f:
          f.write(mutated_html)
    finally:
      self.processing_files.discard(file_path)

  def autonomous_workflow(self, trigger_path, comp_name):
    if trigger_path.endswith(".html"):
      self.mutate_source_code(trigger_path, comp_name)

    context = ""
    for root, _, files in os.walk(TARGET_DIR):
      for file in files:
        if file.endswith((".html", ".ts")) and "node_modules" not in root:
          with open(os.path.join(root, file), "r") as f:
            context += f"\nFILE: {file}\n{f.read()}\n"

    prompt = f"""
        Write a Python PyTest Selenium script for {BASE_URL}.
        Use 'time.sleep({HUMAN_DELAY_SECONDS})' after every click and send_keys.
        CRITICAL: Use 'password' instead of 'pass'. Use By.ID ONLY.
        Context:
        {context}
        """

    test_code = clean_ai_output(self.ask_ai(prompt))
    if test_code:
      with open(GENERATED_TEST_FILE, "w") as f:
        f.write(test_code)
      print(f"🚀 Running Tests...")
      subprocess.run(["pytest", GENERATED_TEST_FILE, "-v", f"--html={REPORT_FILE}", "--self-contained-html"])
      webbrowser.open(f"file://{os.path.abspath(REPORT_FILE)}")

# ----------------- MAIN -----------------
if __name__ == "__main__":
  observer = Observer()
  observer.schedule(SurgicalAgent(), TARGET_DIR, recursive=True)
  observer.start()
  print(f"🤖 Surgical ID Agent Active (No extra code allowed)...")
  try:
    while True: time.sleep(1)
  except KeyboardInterrupt:
    observer.stop()
  observer.join()
