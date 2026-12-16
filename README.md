# Routes commerciales Elite Dangerous (mise à jour quotidienne)

Une page web publique qui affiche, pour le système de vente choisi (Cubeo par défaut), les routes les plus rentables :
distance de saut en Ly, stations, coût d'achat (prix × soute), revente (prix × soute) et profit.
Les données viennent de Spansh (mêmes données EDDN que Inara) et sont recalculées chaque jour.

## Mise en place (une seule fois, environ 10 minutes)
1. Créez un compte gratuit sur github.com, puis un nouveau dépôt **public** (bouton « New »).
2. Dans le dépôt, « Add file » > « Upload files », glissez tout le contenu de ce dossier
   (`update_routes.py`, `README.md`, le dossier `docs` et le dossier `.github`), puis « Commit changes ».
3. Onglet **Actions** > « Mise à jour quotidienne des routes » > **Run workflow**. Attendez la fin (1 à 5 min).
4. Onglet **Settings** > **Pages** > Source : « Deploy from a branch », branche `main`, dossier `/docs`, puis Save.
5. Votre page sera sur `https://VOTRE-PSEUDO.github.io/NOM-DU-DEPOT/`. Partagez ce lien aux autres joueurs.

Ensuite tout est automatique : le script tourne chaque jour à 05h30 UTC.

## Régler l'outil
Ouvrez `update_routes.py` : les réglages sont en haut (systèmes de vente, distance maximale d'achat,
profit minimum, stock minimum...). Pour proposer plusieurs systèmes de vente dans la liste déroulante :
`SELL_SYSTEMS = ["Cubeo", "Sol", "Colonia"]`.

## En cas de problème
Si l'étape 3 échoue ou si la page est vide, ouvrez l'exécution dans l'onglet Actions et copiez-moi le texte
affiché sous « python update_routes.py --debug » : il contient la réponse brute de Spansh et permet d'ajuster le script.
