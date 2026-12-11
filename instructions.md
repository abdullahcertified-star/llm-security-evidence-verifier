
Project: Local AI Cybersecurity Agent — Antigravity + Ollama + Qwen

Act as a senior AI engineer, cybersecurity engineer, DevOps engineer, and autonomous development agent.

I want you to build a functional, locally hosted AI cybersecurity assistant on my existing Windows desktop.

1. My hardware and environment

- OS: Windows 10/11
- GPU: AMD Radeon RX 580 8GB (2048 SP)
- RAM: 16GB
- CPU: Intel Core i5 4th Generation
- IDE: Google Antigravity
- Local AI runtime: Ollama
- Programming language: Python

IMPORTANT:
My hardware is limited. Do not assume NVIDIA CUDA support. Investigate AMD Polaris compatibility and available Vulkan acceleration. Prefer CPU inference if GPU acceleration is unavailable.

Do not recommend purchasing hardware, VPS services, or paid APIs.

2. Project architecture

Build a multi-agent security system with these responsibilities:

Agent A — Antigravity

- Project development
- Code modification
- Debugging
- Tool orchestration
- Documentation
- Implementing approved security fixes

Agent B — Local AI Security Agent

- Runs through Ollama.
- Uses an available local coding/reasoning model.
- Analyzes source code.
- Identifies potential vulnerabilities.
- Explains security weaknesses.
- Recommends secure implementations.
- Reviews proposed patches independently.

Security Tools

- Semgrep
- OWASP ZAP
- Bandit
- Trivy
- Git

Orchestration

- Python
- LangGraph when useful
- MCP server for Antigravity integration

3. Local model setup

First inspect whether Ollama is installed.

If missing:

- Install it using its official Windows installation method.
- Verify that the Ollama service is running.
- Check available RAM and GPU compatibility.

Start with a lightweight model:

qwen2.5-coder:3b

Do not assume this is the final model. Evaluate available local coding models and recommend upgrades only if the hardware can support them.

Verify model availability before downloading.

4. Build the MCP bridge

Create a Python MCP server that exposes these tools:

1. review_code
2. analyze_vulnerability
3. explain_security_finding
4. suggest_secure_fix
5. review_patch

Connect the MCP server to Google Antigravity using its supported MCP configuration.

Requirements:

- Proper exception handling.
- Input validation.
- Timeouts.
- Logging.
- No exposure of the local Ollama API to the public internet.
- Clear tool descriptions.

Test every MCP tool before proceeding.

5. Security assessment capabilities

The system should identify and analyze:

- SQL injection
- Cross-site scripting
- Broken access control
- IDOR
- Authentication weaknesses
- Authorization weaknesses
- Insecure file uploads
- Sensitive information exposure
- Insecure API endpoints
- Dependency vulnerabilities
- Security misconfigurations

Use actual security scanners for findings. The AI must not invent vulnerabilities or claim an issue is confirmed without evidence.

6. Automated remediation workflow

Implement this workflow:

1. Scan an authorized application.
2. Collect scanner findings.
3. Send relevant source code and findings to the local model.
4. Ask the model to explain the vulnerability.
5. Generate a proposed patch.
6. Create a separate Git branch.
7. Run unit tests and security scans again.
8. Compare results before and after the patch.
9. Generate a remediation report.
10. Request human approval before merging or deploying.

Never automatically modify production systems.

7. Safety boundaries

This project is intended for authorized defensive cybersecurity research.

- Use local test applications and intentionally vulnerable applications.
- Do not attack third-party systems.
- Do not access real student records.
- Do not conduct destructive testing.
- Restrict dynamic testing to explicitly authorized targets.
- Require approval before executing potentially dangerous operations.

Do not attempt to bypass Antigravity's policies or safeguards. The local model should perform its own authorized security-analysis tasks through the MCP interface.

8. Development strategy

Work in milestones.

Milestone 1: Inspect hardware, Windows environment, Python and Ollama.

Milestone 2: Install and test the local model.

Milestone 3: Build the Python MCP server.

Milestone 4: Connect MCP to Antigravity.

Milestone 5: Test code review and vulnerability analysis.

Milestone 6: Integrate Semgrep, Bandit and other security tools.

Milestone 7: Build automated patch generation and verification.

Milestone 8: Create a simple security dashboard and reporting system.

9. Important execution instructions

- Actually create the project files.
- Actually install dependencies where possible.
- Execute commands and verify their results.
- Never claim something is installed or working without testing it.
- Do not silently skip errors.
- Explain hardware limitations honestly.
- Avoid unnecessary dependencies.
- Keep the architecture modular.
- Maintain a README with setup and usage instructions.
- Ask me before installing anything that requires elevated privileges, downloading unusually large models, or making potentially destructive changes.
- Do not ask me to configure things manually if you can safely configure them yourself.

If something fails, diagnose it and try a safe alternative.

Final objective

Deliver a working local AI cybersecurity agent where Antigravity can communicate with an independent Ollama-hosted model through MCP, analyze authorized application code, identify security weaknesses, propose fixes, and verify those fixes using established security tools.

Start with Milestone 1. Do not jump ahead or pretend the entire project is complete.
