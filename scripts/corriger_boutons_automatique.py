#!/usr/bin/env python
"""
Script de correction automatique des boutons (Close, Submit, btn-sm)
"""

import os
import re
from pathlib import Path

TEMPLATES_DIR = Path('templates')

def corriger_fichier(file_path):
    """Corrige un fichier template"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            original_content = content
    except Exception as e:
        print(f"Erreur lecture {file_path}: {e}")
        return False
    
    # 1. Corriger "Close" en "Fermer" dans aria-label
    content = re.sub(
        r'aria-label=["\']Close["\']',
        'aria-label="Fermer"',
        content,
        flags=re.IGNORECASE
    )
    
    # 2. Corriger "Close" en "Fermer" dans le texte des boutons (sauf btn-close qui est OK)
    content = re.sub(
        r'(<button[^>]*>)\s*Close\s*(</button>)',
        r'\1Fermer\2',
        content,
        flags=re.IGNORECASE
    )
    
    # 3. Corriger "Submit" en "Enregistrer" dans les boutons
    content = re.sub(
        r'(<button[^>]*>)\s*Submit\s*(</button>)',
        r'\1Enregistrer\2',
        content,
        flags=re.IGNORECASE
    )
    
    # 4. Corriger btn-sm en btn-lg pour les boutons principaux (hors tables)
    # Note: Cette correction est plus délicate, on la fait seulement pour les boutons de modal footer
    content = re.sub(
        r'(<button[^>]*class="[^"]*btn[^"]*btn-sm[^"]*"[^>]*>)',
        lambda m: m.group(1).replace('btn-sm', 'btn-lg') if 'modal-footer' in content[max(0, content.find(m.group(1))-200):content.find(m.group(1))] else m.group(1),
        content
    )
    
    if content != original_content:
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except Exception as e:
            print(f"Erreur écriture {file_path}: {e}")
            return False
    
    return False

def main():
    """Fonction principale"""
    print("🔧 Correction automatique des boutons...\n")
    
    fichiers_corriges = 0
    
    # Parcourir tous les fichiers HTML
    for html_file in TEMPLATES_DIR.rglob('*.html'):
        # Ignorer venv
        if 'venv' in str(html_file) or '__pycache__' in str(html_file):
            continue
        
        if corriger_fichier(html_file):
            fichiers_corriges += 1
            print(f"✅ {html_file}")
    
    print(f"\n✅ Correction terminée")
    print(f"   Fichiers corrigés : {fichiers_corriges}")
    
    return 0

if __name__ == '__main__':
    exit(main())

