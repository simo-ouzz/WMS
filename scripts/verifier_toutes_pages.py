#!/usr/bin/env python
"""
Script de vérification de toutes les pages du projet WMS
Vérifie les problèmes identifiés dans l'analyse détaillée
"""

import os
import re
from pathlib import Path

TEMPLATES_DIR = Path('templates')
ISSUES = {
    'messages_django': [],
    'boutons_close': [],
    'boutons_submit': [],
    'boutons_sm': [],
    'boutons_sans_aria': [],
    'alert_danger_fixe': []
}

def check_file(file_path):
    """Vérifie un fichier template pour les problèmes"""
    issues = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.split('\n')
    except Exception as e:
        return [f"Erreur lecture: {e}"]
    
    for i, line in enumerate(lines, 1):
        # 1. Messages Django avec alert-danger fixe (sans vérification des tags)
        if re.search(r'alert alert-danger.*messages|for.*msg.*in.*messages.*alert-danger', line, re.IGNORECASE):
            if 'message.tags' not in content[max(0, i-10):i+10]:
                issues.append({
                    'type': 'messages_django',
                    'line': i,
                    'issue': 'Messages Django affichés avec alert-danger sans vérification des tags'
                })
        
        # 2. Boutons avec "Close" en anglais
        if re.search(r'Close|aria-label=["\']Close["\']', line, re.IGNORECASE):
            if 'btn-close' not in line.lower() or 'Fermer' not in line:
                issues.append({
                    'type': 'boutons_close',
                    'line': i,
                    'issue': 'Bouton avec "Close" au lieu de "Fermer"'
                })
        
        # 3. Boutons avec "Submit" en anglais
        if re.search(r'>\s*Submit\s*<|Submit["\']', line, re.IGNORECASE):
            issues.append({
                'type': 'boutons_submit',
                'line': i,
                'issue': 'Bouton avec "Submit" au lieu de "Enregistrer"'
            })
        
        # 4. Boutons btn-sm qui devraient être btn-lg (actions principales)
        if re.search(r'btn btn-sm|btn-sm', line, re.IGNORECASE):
            # Vérifier si c'est une action principale (pas dans une table)
            if 'table' not in content[max(0, i-20):i+20].lower():
                issues.append({
                    'type': 'boutons_sm',
                    'line': i,
                    'issue': 'Bouton btn-sm qui devrait être btn-lg pour action principale'
                })
        
        # 5. Boutons iconiques sans aria-label
        if re.search(r'<button[^>]*>.*<i class|btn[^>]*>.*<i class', line, re.IGNORECASE):
            if 'aria-label' not in line.lower() and 'title' not in line.lower():
                # Vérifier si c'est un bouton iconique (seulement icône)
                if re.search(r'<i[^>]*></i>', line) and not re.search(r'>[^<]+<', line):
                    issues.append({
                        'type': 'boutons_sans_aria',
                        'line': i,
                        'issue': 'Bouton iconique sans aria-label'
                    })
    
    return issues

def main():
    """Fonction principale"""
    print("🔍 Vérification de toutes les pages du projet...\n")
    
    total_files = 0
    total_issues = 0
    
    # Parcourir tous les fichiers HTML
    for html_file in TEMPLATES_DIR.rglob('*.html'):
        # Ignorer les fichiers dans venv et autres
        if 'venv' in str(html_file) or '__pycache__' in str(html_file):
            continue
        
        total_files += 1
        issues = check_file(html_file)
        
        if issues:
            total_issues += len(issues)
            print(f"📄 {html_file}")
            for issue in issues:
                print(f"   ⚠️  Ligne {issue['line']}: {issue['issue']}")
                ISSUES[issue['type']].append({
                    'file': str(html_file),
                    'line': issue['line'],
                    'issue': issue['issue']
                })
            print()
    
    # Résumé
    print(f"\n✅ Vérification terminée")
    print(f"   Fichiers vérifiés : {total_files}")
    print(f"   Problèmes trouvés : {total_issues}\n")
    
    print("📊 Répartition par type :")
    for issue_type, items in ISSUES.items():
        if items:
            print(f"   - {issue_type}: {len(items)} problème(s)")
    
    # Générer un rapport
    with open('RAPPORT_VERIFICATION_PAGES.md', 'w', encoding='utf-8') as f:
        f.write("# 📊 Rapport de Vérification - Toutes les Pages\n\n")
        f.write(f"**Date** : 2025-01-27\n")
        f.write(f"**Fichiers vérifiés** : {total_files}\n")
        f.write(f"**Problèmes trouvés** : {total_issues}\n\n")
        
        for issue_type, items in ISSUES.items():
            if items:
                f.write(f"## {issue_type.upper().replace('_', ' ')}\n\n")
                for item in items:
                    f.write(f"- **{item['file']}** (ligne {item['line']}): {item['issue']}\n")
                f.write("\n")
    
    print("\n📝 Rapport généré : RAPPORT_VERIFICATION_PAGES.md")
    
    return 0 if total_issues == 0 else 1

if __name__ == '__main__':
    exit(main())

