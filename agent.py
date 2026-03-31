import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict
from dotenv import load_dotenv
from openai import OpenAI
from github import Github, GithubException

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)
load_dotenv()

class SuperWaddleAgent:
    def __init__(self):
        try:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key: raise ValueError(" OPENAI_API_KEY není v .env správně nastaven!")
            github_token = os.getenv("GITHUB_TOKEN")
            if not github_token: raise ValueError(" GITHUB_TOKEN není v .env správně nastaven!")
            self.openai_client = OpenAI(api_key=api_key)
            self.github_client = Github(github_token)
            user = self.github_client.get_user()
            repo_name = os.getenv("GITHUB_REPO_NAME")
            self.repo = user.get_repo(repo_name)
            self.task_log: List[Dict] = []
            logger.info(f" Agent inicializován v repo: {self.repo.full_name}")
        except Exception as e:
            logger.error(f" Chyba při inicializaci: {str(e)}")
            raise

    def generate_component(self, component_name: str, description: str) -> Optional[str]:
        logger.info(f" Generuji komponentu {component_name}")
        prompt = f\"\"\"
Pokročilý React/TSX . Vytvoř {component_name}.
Popis: {description}
- TypeScript, Next.js
- Komentovaný kód, responzivní UI
- Super Waddle prvky (Button/Card/Header)
Kód bez vysvětlení, pouze jediný codeblock!
\"\"\"
        try:
            response = self.openai_client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4"),
                messages=[
                    {"role": "system", "content": "Jsi React expert, odpovídáš pouze TypeScript kódem v .tsx."},
                    {"role": "user", "content": prompt}
                ],
                temperature=float(os.getenv("OPENAI_TEMPERATURE", 0.7)),
                max_tokens=2500
            )
            code = response.choices[0].message.content.strip()
            if code.startswith("```"): code = code.partition("\n")[2].rpartition("```")[0].strip()
            self.task_log.append({"task": "generate_component", "name": component_name, "status": "success", "timestamp": datetime.now().isoformat()})
            return code
        except Exception as e:
            logger.error(f" Generování selhalo: {e}")
            self.task_log.append({"task": "generate_component", "name": component_name, "status": "failed", "error": str(e), "timestamp": datetime.now().isoformat()})
            return None

    def push_to_github(self, file_path: str, content: str, message: str) -> Optional[str]:
        logger.info(f" Push na GitHub: {file_path}")
        try:
            branch_name = f"feature/{file_path.replace('/', '-')}-{datetime.now().strftime('%H%M%S')}"
            main_branch = self.repo.get_branch("main")
            self.repo.create_git_ref(ref=f"refs/heads/{branch_name}", sha=main_branch.commit.sha)
            self.repo.create_file(path=file_path, message=message, content=content, branch=branch_name)
            pr = self.repo.create_pull(title=message, body=f"AI-generováno: {file_path}", head=branch_name, base="main")
            logger.info(f" Pull request vytvořen: {pr.html_url}")
            self.task_log.append({"task": "push_to_github", "file": file_path, "pr_url": pr.html_url, "status": "success", "timestamp": datetime.now().isoformat()})
            return pr.html_url
        except GithubException as e:
            logger.error(f" Chyba při push: {e.data.get('message') if hasattr(e, 'data') and e.data else e}")
            return None
        except Exception as e:
            logger.error(f" Chyba při push: {str(e)}")
            return None

    def generate_report(self):
        logger.info(" Generuji denní report")
        report = {
            "date": datetime.now().date().isoformat(),
            "timestamp": datetime.now().isoformat(),
            "tasks": self.task_log,
            "status": "success"
        }
        Path("reports").mkdir(exist_ok=True)
        with open(f"reports/report-{datetime.now().date().isoformat()}.json", "w", encoding="utf8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        logger.info(" Report zapsán")
        return report

    def run(self):
        logger.info("="*60)
        logger.info(" AI AGENT WORKFLOW ZAHÁJEN")
        logger.info("="*60)
        components = [("ProductCard", "Produktová karta e-shopu"), ("ShoppingCart", "Nákupní košík"), ("AppHeader", "Hlavička webu"), ("Checkout", "Prodejní stránka / checkout")]
        for i, (name, desc) in enumerate(components, 1):
            logger.info(f"[{i}/{len(components)}] {name}")
            code = self.generate_component(name, desc)
            if code:
                self.push_to_github(f"src/components/{name}.tsx", code, f" AI: {name} component")
        self.generate_report()
        logger.info("="*60)
        logger.info(" HOTOVO")

def main():
    try:
        agent = SuperWaddleAgent()
        agent.run()
        print("\\n Hotovo! Zkontrolujte Pull Requesty a soubory v repo.")
        print("https://github.com/tvojehnizdo/super-waddle-generator/pulls")
    except Exception as e:
        print(f" FATAL ERROR: {e}")

if __name__ == "__main__":
    main()
