"""
PenTest Note-Taker - Automatiza la toma de notas durante sesiones de pentesting
Autor: Alejandro Quinta Fariña
Versión: 1.0
"""

import argparse
import subprocess
import sys
from datetime import datetime
from pathlib import Path
import json
import os

class NoteTaker:
    def __init__(self, base_dir="pentest_notes"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
        self.session_file = self.base_dir / ".current_session"
        
    def start_session(self, target_name):
        """Inicia una nueva sesión de trabajo"""
        if self.session_file.exists():
            print("[!] Ya hay una sesión activa. Usa 'finish' primero o 'force-start' para sobrescribir.")
            return False
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        session_dir = self.base_dir / f"{target_name}_{timestamp}"
        session_dir.mkdir(exist_ok=True)
        
        # Crear subdirectorios
        (session_dir / "screenshots").mkdir(exist_ok=True)
        (session_dir / "files").mkdir(exist_ok=True)
        
        session_data = {
            "target": target_name,
            "start_time": datetime.now().isoformat(),
            "session_dir": str(session_dir),
            "notes_file": str(session_dir / "notes.md")
        }
        
        # Guardar sesión actual
        with open(self.session_file, 'w') as f:
            json.dump(session_data, f)
        
        # Crear archivo de notas inicial
        notes_file = session_dir / "notes.md"
        with open(notes_file, 'w') as f:
            f.write(f"# Pentesting Notes - {target_name}\n\n")
            f.write(f"**Fecha:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")
        
        print(f"[+] Sesión iniciada: {target_name}")
        print(f"[+] Directorio: {session_dir}")
        print(f"[+] Usa 'note', 'exec' o 'screen' para añadir contenido")
        return True
    
    def get_current_session(self):
        """Obtiene los datos de la sesión actual"""
        if not self.session_file.exists():
            print("[!] No hay ninguna sesión activa. Usa 'start <target>' primero.")
            return None
        
        with open(self.session_file, 'r') as f:
            return json.load(f)
    
    def add_note(self, note_text):
        """Añade una nota manual"""
        session = self.get_current_session()
        if not session:
            return False
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        with open(session['notes_file'], 'a') as f:
            f.write(f"## [{timestamp}] Nota\n\n")
            f.write(f"{note_text}\n\n")
        
        print(f"[+] Nota añadida")
        return True
    
    def execute_command(self, command):
        """Ejecuta un comando y registra el output"""
        session = self.get_current_session()
        if not session:
            return False
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        print(f"[*] Ejecutando: {command}")
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=300  # 5 minutos timeout
            )
            
            with open(session['notes_file'], 'a') as f:
                f.write(f"## [{timestamp}] Comando ejecutado\n\n")
                f.write(f"```bash\n{command}\n```\n\n")
                
                if result.stdout:
                    f.write("**Output:**\n```\n")
                    f.write(result.stdout[:2000])  # Limitar a 2000 caracteres
                    if len(result.stdout) > 2000:
                        f.write("\n... (output truncado, ver terminal para salida completa)")
                    f.write("\n```\n\n")
                
                if result.stderr:
                    f.write("**Errores:**\n```\n")
                    f.write(result.stderr[:500])
                    f.write("\n```\n\n")
            
            # Mostrar output en terminal
            if result.stdout:
                print(result.stdout)
            if result.stderr:
                print(result.stderr, file=sys.stderr)
            
            print(f"[+] Comando registrado en notas")
            return True
            
        except subprocess.TimeoutExpired:
            print("[!] Comando excedió el timeout de 5 minutos")
            return False
        except Exception as e:
            print(f"[!] Error ejecutando comando: {e}")
            return False
    
    def take_screenshot(self, description=""):
        """Toma un screenshot y lo referencia en las notas"""
        session = self.get_current_session()
        if not session:
            return False
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_name = f"screenshot_{timestamp}.png"
        screenshot_path = Path(session['session_dir']) / "screenshots" / screenshot_name
        
        # Intentar con diferentes herramientas de screenshot
        commands = [
            f"scrot '{screenshot_path}'",
            f"gnome-screenshot -f '{screenshot_path}'",
            f"import -window root '{screenshot_path}'"  # ImageMagick
        ]
        
        success = False
        for cmd in commands:
            try:
                result = subprocess.run(cmd, shell=True, capture_output=True, timeout=5)
                if result.returncode == 0:
                    success = True
                    break
            except:
                continue
        
        if not success:
            print("[!] No se pudo tomar screenshot. Instala: scrot, gnome-screenshot o imagemagick")
            return False
        
        # Registrar en notas
        time_str = datetime.now().strftime("%H:%M:%S")
        with open(session['notes_file'], 'a') as f:
            f.write(f"## [{time_str}] Screenshot\n\n")
            if description:
                f.write(f"**Descripción:** {description}\n\n")
            f.write(f"![Screenshot](screenshots/{screenshot_name})\n\n")
        
        print(f"[+] Screenshot guardado: {screenshot_name}")
        return True
    
    def finish_session(self):
        """Finaliza la sesión actual y genera resumen"""
        session = self.get_current_session()
        if not session:
            return False
        
        end_time = datetime.now()
        start_time = datetime.fromisoformat(session['start_time'])
        duration = end_time - start_time
        
        # Añadir resumen al final
        with open(session['notes_file'], 'a') as f:
            f.write("---\n\n")
            f.write("## Resumen de Sesión\n\n")
            f.write(f"**Inicio:** {start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**Fin:** {end_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**Duración:** {duration}\n")
        
        print(f"\n[+] Sesión finalizada")
        print(f"[+] Duración: {duration}")
        print(f"[+] Notas guardadas en: {session['notes_file']}")
        
        # Eliminar archivo de sesión actual
        self.session_file.unlink()
        return True
    
    def show_status(self):
        """Muestra el estado de la sesión actual"""
        session = self.get_current_session()
        if not session:
            print("[*] No hay sesión activa")
            return False
        
        print(f"\n[+] Sesión activa: {session['target']}")
        print(f"[+] Iniciada: {session['start_time']}")
        print(f"[+] Directorio: {session['session_dir']}")
        print(f"[+] Archivo de notas: {session['notes_file']}")
        return True


def main():
    parser = argparse.ArgumentParser(
        description="PenTest Note-Taker - Automatiza la documentación de pentesting",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  %(prog)s start htb-box1              # Iniciar sesión
  %(prog)s note "Puerto 80 vulnerable" # Añadir nota
  %(prog)s exec "nmap -sV 10.10.11.23" # Ejecutar y registrar comando
  %(prog)s screen                      # Capturar pantalla
  %(prog)s status                      # Ver sesión actual
  %(prog)s finish                      # Finalizar sesión
        """
    )
    
    parser.add_argument('action', 
                       choices=['start', 'note', 'exec', 'screen', 'status', 'finish'],
                       help='Acción a realizar')
    parser.add_argument('args', nargs='*', help='Argumentos para la acción')
    parser.add_argument('-d', '--dir', default='pentest_notes', 
                       help='Directorio base para las notas (default: pentest_notes)')
    
    args = parser.parse_args()
    
    notetaker = NoteTaker(base_dir=args.dir)
    
    if args.action == 'start':
        if not args.args:
            print("[!] Error: especifica el nombre del target")
            print("    Uso: start <target_name>")
            sys.exit(1)
        notetaker.start_session(args.args[0])
    
    elif args.action == 'note':
        if not args.args:
            print("[!] Error: especifica el texto de la nota")
            print("    Uso: note \"tu nota aquí\"")
            sys.exit(1)
        notetaker.add_note(' '.join(args.args))
    
    elif args.action == 'exec':
        if not args.args:
            print("[!] Error: especifica el comando a ejecutar")
            print("    Uso: exec \"comando\"")
            sys.exit(1)
        notetaker.execute_command(' '.join(args.args))
    
    elif args.action == 'screen':
        description = ' '.join(args.args) if args.args else ""
        notetaker.take_screenshot(description)
    
    elif args.action == 'status':
        notetaker.show_status()
    
    elif args.action == 'finish':
        notetaker.finish_session()


if __name__ == "__main__":
    main()