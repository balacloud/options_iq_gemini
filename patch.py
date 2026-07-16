import sys

def patch():
    with open('/Users/balajik/projects/options_iq_gemini/app.py', 'r') as f:
        content = f.read()

    target = """        # Process the first finalist (directional builder targets one symbol per run).
        # Audit Finding #4 (July 1 2026): surface skipped finalists instead of silently dropping.
        finalist_keys = list(finalists.keys())
        ticker = finalist_keys[0]
        payload_details = finalists[ticker]
        skipped_finalists = finalist_keys[1:]

        ticker = ticker.upper()"""
        
    replacement = """        # Audit Finding #4 (July 1 2026): Loop support
        finalist_keys = list(finalists.keys())
        last_error_response = None
        
        for ticker in finalist_keys:
            payload_details = finalists[ticker]
            skipped_finalists = [k for k in finalist_keys if k != ticker]
            ticker = ticker.upper()"""

    if target not in content:
        print("Target not found")
        sys.exit(1)

    # First, replace the preamble
    new_content = content.replace(target, replacement)
    
    # Next, we need to indent everything from `# FABLE FIX #2: Hard Gate on IV/HV Ratio` 
    # down to the `return jsonify({ ... })` at line 865.
    
    lines = new_content.split('\n')
    
    # Find the start index
    start_idx = -1
    for i, line in enumerate(lines):
        if "# FABLE FIX #2: Hard Gate on IV/HV Ratio (The Core Edge)" in line:
            start_idx = i
            break
            
    # Find the end index
    end_idx = -1
    for i in range(start_idx, len(lines)):
        if "    except Exception as e:" in lines[i]:
            end_idx = i - 1
            # Go backwards to find the empty line before the except
            while lines[end_idx].strip() == '':
                end_idx -= 1
            break
            
    # Indent the block
    for i in range(start_idx, end_idx + 1):
        if lines[i] != "":
            lines[i] = "    " + lines[i]
            
    # Modify the returns to `last_error_response = ...\n                continue`
    for i in range(start_idx, end_idx + 1):
        # We replace `return jsonify({` with `last_error_response = jsonify({` ONLY if it's an error 
        # (status code 400 or 404), wait, it's easier to regex.
        import re
        if "return jsonify({" in lines[i] and not "is_centaur" in lines[i + 13]: # The success return has `is_centaur: True` later
            # Check if it's an error return
            lines[i] = lines[i].replace("return jsonify", "last_error_response = jsonify")
        if "}), 400" in lines[i]:
            lines[i] = lines[i].replace("}), 400", "}), 400\n                continue")
        if "}), 404" in lines[i]:
            lines[i] = lines[i].replace("}), 404", "}), 404\n                continue")
            
    # The success return should still just `return jsonify({...})`
    # Let's verify the success return hasn't been mangled
    
    # Add the final fallback return after the loop
    lines.insert(end_idx + 1, "        return last_error_response")
    lines.insert(end_idx + 2, "")
    
    with open('/Users/balajik/projects/options_iq_gemini/app.py', 'w') as f:
        f.write('\n'.join(lines))
        
    print("Patched successfully")

if __name__ == '__main__':
    patch()
