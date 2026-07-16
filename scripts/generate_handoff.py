import os
import sys
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)

def extract_section(filepath, start_marker, end_marker=None):
    full_path = os.path.join(REPO_ROOT, filepath)
    if not os.path.exists(full_path):
        raise FileNotFoundError(f"generate_handoff.py: source file missing: {full_path}")
    
    with open(full_path, 'r') as f:
        lines = f.readlines()
        
    recording = False
    content = []
    
    for line in lines:
        if line.startswith(start_marker):
            recording = True
        elif recording and end_marker and line.startswith(end_marker):
            break
        elif recording and not end_marker and line.startswith("## ") and not line.startswith(start_marker):
            break
            
        if recording:
            content.append(line)
            
    result = "".join(content).strip()
    if not result:
        raise ValueError(f"generate_handoff.py: marker '{start_marker}' not found in {filepath} — the header may have changed. Fix the script or the doc before generating.")
    return result

def get_latest_phase(filepath="history.md"):
    full_path = os.path.join(REPO_ROOT, filepath)
    if not os.path.exists(full_path):
        raise FileNotFoundError(f"generate_handoff.py: source file missing: {full_path}")
        
    with open(full_path, 'r') as f:
        lines = f.readlines()
        
    phases = [line for line in lines if line.startswith("## Phase")]
    if not phases:
        raise ValueError("generate_handoff.py: No '## Phase' headers found in history.md.")
        
    latest_phase = phases[-1].strip()
    return extract_section(filepath, latest_phase)

def generate_handoff():
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        latest_history = get_latest_phase("history.md")
        active_issues = extract_section("KNOWN_ISSUES.md", "## 🛑 Active Issues")
        
        try:
            audit_state = extract_section("AUDIT.md", "*   **Current State")
        except ValueError:
            # Fallback if AUDIT.md formatting changed
            audit_state = extract_section("AUDIT.md", "## 📅 Weekly Audit Schedule")
            
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ ABORTED — STATE_HANDOFF.md NOT overwritten: {e}")
        sys.exit(1)
        
    handoff_content = f"""# OPTIONS IQ: GEMINI STATE HANDOFF
> **Auto-Generated on:** {timestamp}
> **Purpose:** Single source of truth for the next Gemini session. Read this file immediately upon connecting to understand the exact state of the project.

---

## 1. 🏗️ Latest Architectural Changes (From history.md)
{latest_history}

---

## 2. 🛑 Current Roadblocks & Technical Debt (From KNOWN_ISSUES.md)
{active_issues}

---

## 3. 🛡️ Verification & Audit State (From AUDIT.md)
{audit_state}

---

## 4. 🛰️ The Centaur Bridge (Stage 1 to Stage 2)
- **Schema:** `Docs/CENTAUR_SCHEMA_v2.json`
- **Ingestion:** `POST /analyze/centaur` (Strict jsonschema validation active, TTL: 30-min).
- **Hard Gates:** iv_hv_ratio >= 100.0 (Edge Violation), IVR > 45 (Volatility Tax).
"""

    out_path = os.path.join(REPO_ROOT, "STATE_HANDOFF.md")
    with open(out_path, "w") as f:
        f.write(handoff_content)
        
    print(f"✅ STATE_HANDOFF.md successfully generated at {timestamp}.")

if __name__ == "__main__":
    generate_handoff()
