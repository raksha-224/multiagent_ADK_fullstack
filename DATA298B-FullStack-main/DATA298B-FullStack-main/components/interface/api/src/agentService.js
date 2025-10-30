import fs from "fs";
import path from "path";
import { execFileSync } from "child_process";

export class AgentService {
  constructor() {
    this.initialized = false;
    this.projectRoot = process.cwd(); // portable path for Docker & local
  }

  async initialize() {
    if (!this.initialized) {
      this.initialized = true;
      console.log("🤖 Agent service ready (ADK mode)");
    }
  }

  // ============================================
  // 🧩 Real Google ADK (Python Bridge Only)
  // ============================================
  async runADKPipeline(task) {
    // Resolve Python file in same folder
    const scriptPath = path.resolve(
      path.dirname(new URL(import.meta.url).pathname),
      "adk_service.py"
    );

    console.log("🚀 Running Google ADK via Python...");

    try {
      const output = execFileSync("python", [scriptPath, task], {
        encoding: "utf8",
        timeout: 120000, // 2 min timeout
      });

      const result = JSON.parse(output);
      const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
      const projectDir = path.join(
        this.projectRoot,
        "generated",
        `adk-project-${timestamp}`
      );
      fs.mkdirSync(projectDir, { recursive: true });

      // Write ADK outputs to files
      if (Array.isArray(result)) {
        const fileNames = ["requirements.md", "solution.md", "validation.md"];
        result.forEach((content, idx) => {
          const file = fileNames[idx] || `output-${idx}.txt`;
          fs.writeFileSync(path.join(projectDir, file), content, "utf8");
        });
      }

      console.log("✅ ADK pipeline complete!");
      return { mode: "ADK", projectPath: projectDir, outputs: result };
    } catch (err) {
      console.error("❌ ADK execution failed:", err.message);
      throw new Error("ADK execution failed: " + err.message);
    }
  }
}
