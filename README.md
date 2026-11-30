# 🎞️ Avent Ciné

Un calendrier de l'Avent cinéma pour mobile : 24 films, une case par jour du 1er au 24 décembre.

- **Créer le sien** : importer une liste Letterboxd (copier-coller ou export CSV), ranger les 24 cases, partager le lien.
- **Partage sans compte** : tout le calendrier est encodé dans l'URL, et chaque visiteur garde ses cases ouvertes et ses films vus sur son appareil.
- Chaque case renvoie vers la fiche du film sur Letterboxd.

Projet non affilié à Letterboxd.

## Affiches et infos films

- `scripts/scrape_letterboxd.py` tourne dans GitHub Actions (`.github/workflows/scrape.yml`) à chaque modification de `index.html`. Il récupère sur Letterboxd l'affiche, le réalisateur et la note de chaque film de la sélection par défaut, et les enregistre dans `data/films.json`. On peut aussi le relancer à la main depuis l'onglet Actions.
- Si le secret `TMDB_API_KEY` est défini dans le dépôt, le script se rabat sur TMDB quand Letterboxd bloque.
- Pour les calendriers créés par les visiteurs, l'app cherche les affiches sur TMDB si `TMDB_KEY` est renseignée en haut du script dans `index.html`.
