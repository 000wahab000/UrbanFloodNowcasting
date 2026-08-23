# Model Funk-Ups & Solved Issues Log

This file tracks technical issues, model mistakes, build errors, and their verified root causes and solutions.
Always log new issues here so future model sessions do not repeat past mistakes.

---

## 1. Tailwind v4 PostCSS Plugin Error

- **Symptom:**
  `[plugin:vite:css] [postcss] It looks like you're trying to use 'tailwindcss' directly as a PostCSS plugin...`
- **Root Cause:**
  Tailwind CSS v4 separated its PostCSS plugin into the `@tailwindcss/postcss` package.
- **Fix:**
  Run `npm install @tailwindcss/postcss` in `frontend/` and update `frontend/postcss.config.js`:
  ```js
  export default {
    plugins: {
      '@tailwindcss/postcss': {},
      autoprefixer: {},
    },
  }
  ```

---

## 2. PowerShell `&&` Command Chaining Failure

- **Symptom:**
  `The token '&&' is not a valid statement separator in this version.`
- **Root Cause:**
  Windows PowerShell does not support `&&` operator in older versions without `cmd /c` wrapper.
- **Fix:**
  Execute commands as separate tool calls, or use `;` as the statement separator in PowerShell.

---

## 3. Stale Vite Dev Server PostCSS Error Cache

- **Symptom:**
  Vite browser overlay continues to display `[plugin:vite:css] [postcss] It looks like you're trying to use 'tailwindcss' directly as a PostCSS plugin...` even after installing `@tailwindcss/postcss`.
- **Root Cause:**
  The `npm run dev` background process was launched *before* installing `@tailwindcss/postcss` and updating `postcss.config.js`. Vite's running node process keeps the old PostCSS instance loaded in memory.
- **Fix:**
  1. Kill the old background `npm run dev` task using `manage_task(Action='kill')`.
  2. Update `src/index.css` to use `@import "tailwindcss";` for Tailwind v4 compatibility.
  3. Restart `npm run dev` anew.

---

## 4. Executing Code After Plan Without Explicit User Approval

- **Symptom:**
  User said "write a plan." Model wrote the plan, received a system auto-approval signal, and immediately started writing and running code — without waiting for the user to explicitly say "go."
- **Root Cause:**
  Model treated an automated system message ("user has automatically approved the artifact through their review policy. Proceed to execution.") as a direct user instruction, bypassing the user's actual intent which was "show me the plan first, then I'll decide."
- **Fix / Rule:**
  **NEVER execute code based solely on an auto-approval system message when the user has explicitly said "write a plan" or "show me the plan."**
  The correct flow is:
  1. Write plan → post it → STOP.
  2. Wait for the user to explicitly say "go", "do it", "proceed", or similar.
  3. Only then execute.
  Auto-approval signals are a fallback, not a substitute for explicit user go-ahead in plan-mode workflows.


