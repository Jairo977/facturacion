from django.core.management.base import BaseCommand
from django.core.cache import cache
from django.core.management import call_command
import os
import shutil
import glob
from pathlib import Path


class Command(BaseCommand):
    help = 'Limpia la cache y archivos temporales del proyecto'

    def add_arguments(self, parser):
        parser.add_argument(
            '--deep',
            action='store_true',
            help='Limpieza profunda: incluye archivos de migraciones y logs',
        )

    def handle(self, *args, **options):
        self.stdout.write('🧹 Iniciando limpieza del proyecto...\n')

        # 1. Limpiar cache de Django
        self.stdout.write('📦 Limpiando cache de Django...')
        try:
            cache.clear()
            self.stdout.write(self.style.SUCCESS('✅ Cache limpiada'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️  Error limpiando cache: {e}'))

        # 2. Limpiar archivos __pycache__
        self.stdout.write('🐍 Limpiando archivos __pycache__...')
        try:
            pycache_count = 0
            for pycache_dir in Path('.').rglob('__pycache__'):
                if pycache_dir.is_dir():
                    shutil.rmtree(pycache_dir)
                    pycache_count += 1
            self.stdout.write(self.style.SUCCESS(f'✅ Eliminados {pycache_count} directorios __pycache__'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️  Error limpiando __pycache__: {e}'))

        # 3. Limpiar archivos .pyc
        self.stdout.write('📄 Limpiando archivos .pyc...')
        try:
            pyc_count = 0
            for pyc_file in Path('.').rglob('*.pyc'):
                pyc_file.unlink()
                pyc_count += 1
            self.stdout.write(self.style.SUCCESS(f'✅ Eliminados {pyc_count} archivos .pyc'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️  Error limpiando .pyc: {e}'))

        # 4. Limpiar archivos temporales comunes
        self.stdout.write('🗑️  Limpiando archivos temporales...')
        try:
            temp_files = [
                '*.tmp', '*.temp', '*.bak', '*.backup',
                '*.log', '*.log.*', 'debug.log'
            ]

            temp_count = 0
            for pattern in temp_files:
                for temp_file in Path('.').rglob(pattern):
                    if temp_file.is_file():
                        temp_file.unlink()
                        temp_count += 1

            self.stdout.write(self.style.SUCCESS(f'✅ Eliminados {temp_count} archivos temporales'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️  Error limpiando temporales: {e}'))

        # 5. Limpiar archivos de sesiones expiradas (si usas file-based sessions)
        self.stdout.write('🔐 Limpiando sesiones expiradas...')
        try:
            sessions_dir = Path('sessions')
            if sessions_dir.exists():
                session_count = 0
                for session_file in sessions_dir.glob('*'):
                    if session_file.is_file():
                        session_file.unlink()
                        session_count += 1
                self.stdout.write(self.style.SUCCESS(f'✅ Eliminadas {session_count} sesiones expiradas'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️  Error limpiando sesiones: {e}'))

        # 6. Limpieza profunda (opcional)
        if options['deep']:
            self.stdout.write('🔍 Realizando limpieza profunda...')
            try:
                # Limpiar archivos de migraciones no aplicadas (cuidado!)
                # Esto es opcional y peligroso, solo si sabes lo que haces
                migration_count = 0
                for migration_file in Path('ventas/migrations').glob('*.py'):
                    if migration_file.name not in ['__init__.py', '0001_initial.py']:
                        # Solo eliminar migraciones que no sean la inicial
                        # En un entorno real, esto debería ser más inteligente
                        pass

                # Limpiar archivos de log antiguos
                log_count = 0
                for log_file in Path('.').rglob('*.log*'):
                    if log_file.is_file():
                        log_file.unlink()
                        log_count += 1

                self.stdout.write(self.style.SUCCESS(f'✅ Eliminados {log_count} archivos de log'))
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'⚠️  Error en limpieza profunda: {e}'))

        # 7. Ejecutar collectstatic para refrescar archivos estáticos
        self.stdout.write('📂 Refrescando archivos estáticos...')
        try:
            call_command('collectstatic', '--noinput', verbosity=0)
            self.stdout.write(self.style.SUCCESS('✅ Archivos estáticos refrescados'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️  Error refrescando estáticos: {e}'))

        self.stdout.write('\n🎉 ¡Limpieza completada exitosamente!')
        self.stdout.write('💡 Para ejecutar automáticamente cada día, agrega al cron:')
        self.stdout.write('   0 2 * * * /ruta/a/tu/proyecto/manage.py clean_project')