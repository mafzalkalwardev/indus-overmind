@echo off
cd /d "%~dp0"
gh auth status || gh auth login || goto failed
git init -b main || goto failed
git add -- .gitignore .github/workflows/windows.yml Start.cmd Publish.cmd Demo.cmd README.md desktop.py engine.py test_engine.py demo.py || goto failed
git -c user.name=Overmind -c user.email=overmind@localhost commit -m "Initial INDUS OVERMIND desktop alpha" || goto failed
gh repo create mafzalkalwardev/indus-overmind --private --source=. --remote=origin --push || goto failed
gh repo view --web
pause
exit /b 0
:failed
echo Check the message above. No existing remote will be overwritten.
pause
exit /b 1
