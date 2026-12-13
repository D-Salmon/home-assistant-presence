# Simulation de présence pour Home Assistant

Cette intégration locale pilote six lumières et un ou plusieurs volets. La carte propose trois onglets, **Éclairage**, **Volets** et **Alarme**. La simulation est désactivée à la première installation.

## Installation privée

1. Dans GitHub, ouvrez **Code → Download ZIP** et décompressez l’archive. Si vous avez déjà la version YAML, désactivez la simulation et retirez son package avant de redémarrer pour éviter deux automatismes concurrents. Notez vos anciens horaires pour les reporter.
2. Copiez le dossier `custom_components/simulation_presence` dans `/config/custom_components/`. Vérifiez la présence de `/config/custom_components/simulation_presence/manifest.json`.
3. Redémarrez Home Assistant, puis ouvrez **Paramètres → Appareils et services → Ajouter une intégration → Simulation de présence**. Si elle n’apparaît pas, actualisez la page.
4. Choisissez six entités distinctes de type `light` pour la cuisine, le bureau, le couloir et les trois chambres. Sélectionnez les volets de type `cover` individuellement ou leur groupe. Évitez les groupes qui se chevauchent et excluez les portes de garage. Utilisez des volets avec retour d’état. Les équipements se changent ensuite via **⋮ → Reconfigurer**.
5. Dans votre tableau de bord, choisissez **Modifier → Ajouter une carte → Manuel** et collez [carte_presence.yaml](carte_presence.yaml). Les deux boutons partagent le même onglet entre appareils. Pour trois vues indépendantes, utilisez [tableau_presence.yaml](tableau_presence.yaml) dans un nouveau tableau de bord vide. Ne remplacez pas la configuration de votre tableau existant.
6. Si une entité manque, vérifiez les identifiants dans la fiche de l’intégration et adaptez la carte en cas de suffixe. Réglez les horaires avant d’activer la simulation.

Les sélections et paramètres restent dans Home Assistant. La structure suit les [exigences HACS](https://www.hacs.xyz/docs/publish/integration/). Les [dépôts privés](https://www.hacs.xyz/docs/publish/start/) nécessitent une installation et des mises à jour manuelles. Pour mettre à jour, désactivez la simulation, sauvegardez votre configuration, remplacez le dossier de l’intégration et redémarrez.

## Fonctionnement

- La simulation reprend après redémarrage si elle était active. Quand elle est activée, elle commande les équipements dès la première évaluation puis chaque minute. Elle peut annuler une commande manuelle. L’arrêt laisse les équipements dans leur état courant.
- Une marge commune de 0 à 30 minutes fait varier les horaires chaque jour. L’ouverture et la fermeture restent au plus tôt à l’heure choisie, avec des réglages distincts du lundi au vendredi et du samedi au dimanche. Les horaires sont locaux, à la minute, sans passage de minuit.
- Cuisine le matin de 7 h à 8 h 30 en semaine, de 8 h à 9 h 30 le week-end, avant variation. Pendant le repas, l’éclairage peut démarrer plus tôt ou finir plus tard pour couvrir toute la durée demandée.
- Par défaut, la soirée commence après le coucher du soleil et au plus tôt à 18 h. Cuisine et bureau peuvent être allumés ensemble. Le couloir prend le relais quand les deux sont éteints. La fin de soirée vise 23 h. Le repas reste indépendant de la luminosité.
- De zéro à deux chambres à la fois, pendant 30 minutes à partir de l’ouverture puis le soir jusqu’à la fermeture ou l’extinction générale. La durée minimale du soir permet d’anticiper une fermeture précoce. Une nouvelle combinaison est choisie à chaque intervalle. Les limites dépendent du retour d’état réel des appareils.
- Des horaires incohérents suspendent les commandes. Corrigez les heures sur la carte. Vérifiez le comportement en votre présence avant de partir.

## Alarme Somfy Protect

Dans la fiche de l’intégration, ouvrez **⋮ → Reconfigurer** pour choisir la centrale et les éclairages de l’alerte. La centrale proposée est `alarm_control_panel.somfy_home_alarm_maison`. Depuis la version 1.1.1, les six lumières de la simulation sont toujours incluses. Dans **Lumières supplémentaires pour l’alerte**, sélectionnez uniquement les autres éclairages à faire clignoter. Les anciens choix sont conservés comme ajouts. Les identifiants en double sont ignorés. Ces ajouts ne participent pas à la simulation. Pour une mise à jour depuis la version 1.0, remplacez aussi la carte et redémarrez Home Assistant.

Dans **Outils de développement → États**, vérifiez que la centrale passe à `triggered` pendant une alerte puis quitte cet état à la fin. La durée dépend du retour de la centrale, qui peut différer de celle de la sirène. L’intégration ne commande jamais l’alarme.

L’onglet **Alarme** active le clignotement indépendamment de la simulation. Par défaut, il est désactivé. Lors du déclenchement, la simulation se suspend. Les lampes disponibles alternent ensemble, une seconde allumées et une seconde éteintes par défaut. Les délais réels dépendent des appareils. Sélectionnez des éclairages adaptés et évitez le clignotement en présence de personnes photosensibles.

À la sortie de cet état, y compris si la centrale devient indisponible, le clignotement s’arrête. La restauration tente de rétablir les états précédents si elle est activée. La simulation reprend ensuite selon l’horaire si son interrupteur est actif. Sans restauration, les lampes restent dans leur dernier état jusqu’à la prochaine commande. La capture des états est en mémoire et ne survit pas à un redémarrage durant l’alerte.

## Vérification

Depuis la racine, lancez `python -m unittest discover -s tests`. Les tests couvrent le planning et les transitions de l’alarme avec des appareils simulés. Validez aussi le chargement, les commandes physiques et les retours d’état sur votre instance Home Assistant.
