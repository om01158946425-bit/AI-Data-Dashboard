@echo off
cd /d "%~dp0"
echo Close the backend and frontend windows first if they are open.
echo Updating project files from the newest datavision-phase2 archive in Downloads...
python -c "import tarfile,shutil,os,sys,glob,tempfile;dl=os.path.join(os.environ['USERPROFILE'],'Downloads');fs=glob.glob(os.path.join(dl,'datavision-phase2*.tar.gz'));a=max(fs,key=os.path.getmtime);t=tempfile.mkdtemp();tarfile.open(a).extractall(t);shutil.copytree(os.path.join(t,'datavision'),sys.argv[1],dirs_exist_ok=True);print('Updated from',a)" "%~dp0."
python -c "import pathlib,shutil;[shutil.rmtree(p,ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
echo.
pause
