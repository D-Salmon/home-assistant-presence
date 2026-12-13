# Simulation de présence pour Home Assistant

Cette intégration locale pilote six lumières et un ou plusieurs volets. La carte propose deux onglets, **Éclairage** et **Volets**. La simulation est désactivée à la première installation.

## Installation privée

1. Dans GitHub, ouvrez **Code → Download ZIP** et décompressez l’archive. Si vous avez déjà la version YAML, désactivez la simulation et retirez son package avant de redémarrer pour éviter deux automatismes concurrents. Notez vos anciens horaires pour les reporter.
2. Copiez le dossier `custom_components/simulation_presence` dans `/config/custom_components/`. Vérifiez la présence de `/config/custom_components/simulation_presence/manifest.json`.
3. Redémarrez Home Assistant, puis ouvrez **Paramètres → Appareils et services → Ajouter une intégration → Simulation de présence**. Si elle n’apparaît pas, actualisez la page.
4. Choisissez six entités distinctes de type `light` pour la cuisine, le bureau, le couloir et les trois chambres. Sélectionnez les volets de type `cover` individuellement ou leur groupe. Évitez les groupes qui se chevauchent et excluez les portes de garage. Utilisez des volets avec retour d’état. Les équipements se changent ensuite via **⋮ → Reconfigurer**.
5. Dans votre tableau de bord, choisissez **Modifier → Ajouter une carte → Manuel** et collez [carte_presence.yaml](carte_presence.yaml). Les deux boutons partagent le même onglet entre appareils. Pour deux vues indépendantes, utilisez [tableau_presence.yaml](tableau_presence.yaml) dans un nouveau tableau de bord vide. Ne remplacez pas la configuration de votre tableau existant.
6. Si une entité manque, vérifiez les identifiants dans la fiche de l’intégration et adaptez la carte en cas de suffixe. Réglez les horaires avant d’activer la simulation.

Les sélections et paramètres restent dans Home Assistant. La structure suit les [exigences HACS](https://www.hacs.xyz/docs/publish/integration/). Les [dépôts privés](https://www.hacs.xyz/docs/publish/start/) nécessitent une installation et des mises à jour manuelles. Pour mettre à jour, désactivez la simulation, sauvegardez votre configuration, remplacez le dossier de l’intégration et redémarrez.

## Fonctionnement

- La simulation reprend après redémarrage si elle était active. Quand elle est activée, elle commande les équipements dès la première évaluation puis chaque minute. Elle peut annuler une commande manuelle. L’arrêt laisse les équipements dans leur état courant.
- Une marge commune de 0 à 30 minutes fait varier les horaires chaque jour. L’ouverture et la fermeture restent au plus tôt à l’heure choisie, avec des réglages distincts du lundi au vendredi et du samedi au dimanche. Les horaires sont locaux, à la minute, sans passage de minuit.
- Cuisine le matin de 7 h à 8 h 30 en semaine, de 8 h à 9 h 30 le week-end, avant variation. Pendant le repas, l’éclairage peut démarrer plus tôt ou finir plus tard pour couvrir toute la durée demandée.
- Par défaut, la soirée commence après le coucher du soleil et au plus tôt à 18 h. Cuisine et bureau peuvent être allumés ensemble. Le couloir prend le relais quand les deux sont éteints. La fin de soirée vise 23 h. Le repas reste indépendant de la luminosité.
- De zéro à deux chambres à la fois, pendant 30 minutes à partir de l’ouverture puis le soir jusqu’à la fermeture ou l’extinction générale. La durée minimale du soir permet d’anticiper une fermeture précoce. Une nouvelle combinaison est choisie à chaque intervalle. Les limites dépendent du retour d’état réel des appareils.
- Des horaires incohérents suspendent les commandes. Corrigez les heures sur la carte. Vérifiez le comportement en votre présence avant de partir.

## Vérification

Depuis la racine, lancez `python -m unittest discover -s tests`. Les tests couvrent le calcul du planning. Validez aussi le chargement, les commandes physiques et les retours d’état sur votre instance Home Assistant.
