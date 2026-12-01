# Mise à jour v4 — inscription complète, e-mails, suivi des paiements

## Ce qui change
1. **Page d'inscription** : nom du parent, téléphone et e-mail sont **obligatoires** (pas dans l'admin). Photo de l'enfant **facultative** (privée, jamais publique, réduite automatiquement par le navigateur).
2. **Admin** : on peut **ajouter / changer / supprimer la photo** dans la fiche d'inscription et la fiche membre.
3. **E-mail de notification** à chaque inscription (adresse réglée dans Admin → Contenu du site → Notifications).
4. **Admin → E-mails** : programmer un message pour les parents (tous, un groupe ou un seul), avec `{parent}` et `{child}` remplacés par les vrais noms ; bouton « M'envoyer un test » ; suivi des envois et des échecs.
5. **Admin → Membres** : séances présentes, mois payés / dus, état du paiement.
   - Règle : le 1er mois est dû dès la 1re séance présente ; **4 séances présentes = 1 mois** (la 5e ouvre le 2e mois…). « En retard » compte comme présent.
   - Tarif par défaut **50 DT**. Changer pour **tous** (bloc en haut de la page Membres) ou pour **un seul** (fiche membre → Modifier → Tarif particulier).
   - Paiement : « Nombre de mois payés » ; montant vide = tarif × mois.

Aucune nouvelle bibliothèque Python à installer. La base se met à jour toute seule au redémarrage.

## Étapes (une par une)
**A. Sur votre ordinateur** : copier le projet dans `~/club_repo` (mêmes commandes que d'habitude), puis `git add -A`, `git commit -m "v4"`, `git push`.

**B. Sur le VPS** (en root) :
```
cd /home/club/young_engineers && sudo -u club git pull
```

**C. E-mails (réglages SMTP).** Ouvrez le fichier de configuration : `nano /home/club/young_engineers/.env` et ajoutez (avec VOS valeurs) :
```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_SECURITY=starttls
SMTP_USER=votre.adresse@gmail.com
SMTP_PASSWORD=le-mot-de-passe-d-application
SMTP_FROM=votre.adresse@gmail.com
SITE_URL=https://young-engineers.netlify.app
```
Gmail : il faut la validation en 2 étapes, puis un « mot de passe d'application » (compte Google → Sécurité). N'utilisez pas votre vrai mot de passe. Ne le partagez jamais dans une conversation.

**D. Redémarrer** : `systemctl restart young-engineers` puis `curl -s http://127.0.0.1:8002/healthz`

**E. Dans l'admin** : Contenu du site → Notifications → saisir l'adresse qui doit recevoir les inscriptions → Enregistrer. Puis E-mails → « M'envoyer un test ».

Les messages programmés sont envoyés par l'application elle-même (vérification toutes les 30 secondes), sans tâche à installer.
