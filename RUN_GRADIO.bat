@echo off
echo ========================================
echo   Entity Linking - Gradio Version
echo ========================================
echo.

cd backend
call venv\Scripts\activate
cd ..

echo Starting Gradio app...
echo Browser will open automatically!
echo.

python app_gradio.py

pause
