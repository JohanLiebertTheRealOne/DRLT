#!/usr/bin/env python3
"""
Convertisseur vidéo pour DaVinci Resolve Linux
Convertit les vidéos en format compatible avec Resolve
"""

import subprocess
import sys
import os
from pathlib import Path

def check_ffmpeg():
    """Vérifie si ffmpeg est installé"""
    try:
        subprocess.run(['ffmpeg', '-version'], 
                      stdout=subprocess.DEVNULL, 
                      stderr=subprocess.DEVNULL)
        return True
    except FileNotFoundError:
        return False

def get_available_codecs():
    """Détecte les codecs disponibles dans FFmpeg"""
    try:
        result = subprocess.run(['ffmpeg', '-codecs'], 
                              capture_output=True, 
                              text=True)
        output = result.stdout
        
        codecs = {
            'dnxhd': 'dnxhd' in output.lower(),
            'prores': 'prores' in output.lower(),
            'ffv1': 'ffv1' in output.lower(),
            'mjpeg': 'mjpeg' in output.lower()
        }
        return codecs
    except:
        return {}

def convert_to_resolve_format(input_file, output_file=None, codec="auto", quality="high"):
    """
    Convertit une vidéo pour DaVinci Resolve
    
    Codecs disponibles:
    - 'auto': Détection automatique du meilleur codec
    - 'dnxhd': DNxHD (recommandé, haute qualité)
    - 'prores': ProRes (excellente qualité)
    - 'mjpeg': Motion JPEG (compatible partout)
    - 'ffv1': FFV1 (lossless, gros fichiers)
    
    Quality: 'proxy', 'medium', 'high'
    """
    
    if not os.path.exists(input_file):
        print(f"❌ Erreur : Le fichier '{input_file}' n'existe pas")
        return False
    
    # Définir le nom du fichier de sortie
    if output_file is None:
        input_path = Path(input_file)
        output_file = input_path.parent / f"{input_path.stem}_resolve.mov"
    
    # Détecter les codecs disponibles
    available = get_available_codecs()
    
    print(f"🎬 Conversion de : {input_file}")
    print(f"📁 Sortie : {output_file}")
    
    # Choisir le codec automatiquement
    if codec == "auto":
        if available.get('dnxhd'):
            codec = "dnxhd"
        elif available.get('prores'):
            codec = "prores"
        elif available.get('mjpeg'):
            codec = "mjpeg"
        else:
            codec = "ffv1"
    
    print(f"⚙️  Codec sélectionné : {codec.upper()}")
    
    # Configuration selon le codec
    if codec == "dnxhd":
        # DNxHD nécessite des résolutions spécifiques
        cmd = [
            'ffmpeg',
            '-i', input_file,
            '-c:v', 'dnxhd',
            '-profile:v', 'dnxhd_hq_mov',
            '-vf', 'scale=1920:1080,fps=25',  # Forcer 1080p@25fps pour DNxHD
            '-b:v', '185M' if quality == 'high' else '120M',
            '-pix_fmt', 'yuv422p',
            '-c:a', 'pcm_s16le',
            '-ar', '48000',
            '-y',
            str(output_file)
        ]
        
    elif codec == "prores":
        # ProRes profiles: 0=Proxy, 1=LT, 2=Standard, 3=HQ
        profile = '3' if quality == 'high' else '2' if quality == 'medium' else '0'
        cmd = [
            'ffmpeg',
            '-i', input_file,
            '-c:v', 'prores_ks',
            '-profile:v', profile,
            '-pix_fmt', 'yuv422p10le',
            '-c:a', 'pcm_s16le',
            '-ar', '48000',
            '-y',
            str(output_file)
        ]
        
    elif codec == "mjpeg":
        # Motion JPEG - compatible partout mais gros fichiers
        qscale = '2' if quality == 'high' else '5' if quality == 'medium' else '8'
        cmd = [
            'ffmpeg',
            '-i', input_file,
            '-c:v', 'mjpeg',
            '-qscale:v', qscale,
            '-pix_fmt', 'yuvj422p',
            '-c:a', 'pcm_s16le',
            '-ar', '48000',
            '-y',
            str(output_file)
        ]
        
    elif codec == "ffv1":
        # FFV1 - Lossless
        cmd = [
            'ffmpeg',
            '-i', input_file,
            '-c:v', 'ffv1',
            '-level', '3',
            '-coder', '1',
            '-context', '1',
            '-g', '1',
            '-pix_fmt', 'yuv422p',
            '-c:a', 'pcm_s16le',
            '-ar', '48000',
            '-y',
            str(output_file)
        ]
    
    else:
        print(f"❌ Codec '{codec}' non reconnu")
        return False
    
    try:
        print("\n⏳ Conversion en cours...\n")
        result = subprocess.run(cmd)
        
        if result.returncode == 0:
            print(f"\n✅ Conversion réussie !")
            print(f"📦 Fichier créé : {output_file}")
            
            # Afficher la taille du fichier
            size_mb = os.path.getsize(output_file) / (1024 * 1024)
            print(f"💾 Taille : {size_mb:.2f} MB")
            return True
        else:
            print(f"\n❌ Erreur lors de la conversion")
            return False
        
    except subprocess.CalledProcessError as e:
        print(f"\n❌ Erreur lors de la conversion : {e}")
        return False
    except Exception as e:
        print(f"\n❌ Erreur inattendue : {e}")
        return False

def batch_convert(input_folder, output_folder=None, codec="auto", quality="high"):
    """Convertit tous les fichiers vidéo d'un dossier"""
    
    video_extensions = ['.mp4', '.mkv', '.mov', '.avi', '.mts', '.m2ts', '.webm', '.flv']
    
    input_path = Path(input_folder)
    if not input_path.exists():
        print(f"❌ Le dossier '{input_folder}' n'existe pas")
        return
    
    if output_folder is None:
        output_path = input_path / "resolve_converted"
    else:
        output_path = Path(output_folder)
    
    output_path.mkdir(exist_ok=True)
    
    video_files = [f for f in input_path.iterdir() 
                   if f.suffix.lower() in video_extensions]
    
    if not video_files:
        print("❌ Aucun fichier vidéo trouvé")
        return
    
    print(f"\n📂 {len(video_files)} fichier(s) à convertir\n")
    
    success = 0
    for i, video_file in enumerate(video_files, 1):
        print(f"\n{'='*60}")
        print(f"Fichier {i}/{len(video_files)}")
        print(f"{'='*60}")
        
        output_file = output_path / f"{video_file.stem}_resolve.mov"
        if convert_to_resolve_format(str(video_file), str(output_file), codec, quality):
            success += 1
    
    print(f"\n{'='*60}")
    print(f"✅ Terminé : {success}/{len(video_files)} conversions réussies")
    print(f"{'='*60}")

def main():
    """Fonction principale"""
    
    print("="*60)
    print("🎥 CONVERTISSEUR POUR DAVINCI RESOLVE (Linux)")
    print("="*60)
    
    # Vérifier FFmpeg
    if not check_ffmpeg():
        print("\n❌ FFmpeg n'est pas installé !")
        print("\nInstallez-le avec :")
        print("  sudo apt install ffmpeg")
        sys.exit(1)
    
    # Afficher les codecs disponibles
    available = get_available_codecs()
    print("\n📋 Codecs disponibles :")
    for codec, available_status in available.items():
        status = "✅" if available_status else "❌"
        print(f"  {status} {codec.upper()}")
    
    if len(sys.argv) < 2:
        print("\n📖 UTILISATION :")
        print(f"  {sys.argv[0]} <fichier_video> [codec] [quality]")
        print(f"  {sys.argv[0]} --batch <dossier> [codec] [quality]")
        print("\n🎨 CODECS disponibles :")
        print("  auto     - Détection automatique (par défaut)")
        print("  dnxhd    - DNxHD (recommandé)")
        print("  prores   - Apple ProRes")
        print("  mjpeg    - Motion JPEG")
        print("  ffv1     - FFV1 Lossless")
        print("\n🎯 QUALITÉS :")
        print("  proxy    - Basse qualité")
        print("  medium   - Qualité moyenne")
        print("  high     - Haute qualité (par défaut)")
        print("\n📝 EXEMPLES :")
        print(f"  {sys.argv[0]} ma_video.mp4")
        print(f"  {sys.argv[0]} ma_video.mp4 mjpeg high")
        print(f"  {sys.argv[0]} --batch ./mes_videos/ dnxhd high")
        sys.exit(1)
    
    codec = sys.argv[2] if len(sys.argv) > 2 else "auto"
    quality = sys.argv[3] if len(sys.argv) > 3 else "high"
    
    if sys.argv[1] == "--batch":
        if len(sys.argv) < 3:
            print("❌ Spécifiez un dossier pour la conversion par lot")
            sys.exit(1)
        folder = sys.argv[2]
        codec = sys.argv[3] if len(sys.argv) > 3 else "auto"
        quality = sys.argv[4] if len(sys.argv) > 4 else "high"
        batch_convert(folder, codec=codec, quality=quality)
    else:
        input_file = sys.argv[1]
        convert_to_resolve_format(input_file, codec=codec, quality=quality)

if __name__ == "__main__":
    main()
