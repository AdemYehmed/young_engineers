# Mise à jour : nouveau design « Inscrivez-vous maintenant »

## Ce qui change
- Nouveau design (marine 60 % / bleu-turquoise 30 % / orange 10 %), police Cairo en local, robot animé, barre en verre, barre « Inscrivez-vous » fixe sur mobile. Arabe (RTL), français, anglais.
- Plus aucun « préinscription » : « Inscrivez-vous maintenant » puis étape de confirmation (nous appelons le parent).
- Formulaire simple : prénom de l'enfant, âge, téléphone du parent (le reste est facultatif, sous « Ajouter des détails »).
- Groupes : 7–11 ans dimanche 15:00–17:00 ; 12–17 ans dimanche 09:00–12:00. L'âge maximum devient 17.
- Adresse, bouton « Voir sur la carte », WhatsApp (21625676360).
- « Places restantes » : affichées SEULEMENT si vous saisissez un nombre de places dans Admin → Membres → Groupes. Sinon rien n'est affiché.
- Photos : la bande de photos apparaît seulement s'il y a des photos publiques (avec accord des parents) dans la galerie.
- La base se met à jour toute seule au redémarrage. Les textes que vous n'avez pas modifiés sont remplacés ; ceux que vous avez modifiés dans l'admin ne sont pas touchés.

## Pas encore inclus
- Avis de parents : aucun avis réel n'existe encore, donc aucun faux avis n'est affiché. Envoyez-nous de vrais avis (avec l'accord des parents) et on ajoute la section.

## Étapes
1. Ordinateur : `cd ~/club_repo` puis copier le nouveau code SANS écraser `netlify_front/netlify.toml` (il contient l'adresse de votre VPS) :
   `rsync -a --exclude '.git' --exclude 'netlify_front/netlify.toml' ~/Downloads/young_engineers/ ./`
2. `git status --short`, puis `git add -A`, `git commit -m "Nouveau design"`, `git push`.
3. VPS : `cd /home/club/young_engineers && sudo -u club git pull && systemctl restart young-engineers`.
4. Netlify se met à jour tout seul après le push (polices et CSS).
5. Vérifier : le site en arabe, français, anglais ; l'inscription de test (puis supprimer cette inscription dans l'admin).
