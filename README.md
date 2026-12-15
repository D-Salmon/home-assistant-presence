# Simulation de présence pour Home Assistant

![Maison éclairée](custom_components/simulation_presence/brand/icon.png)

[Dernière version stable](https://github.com/D-Salmon/home-assistant-presence/releases/latest)

Cette intégration locale pilote six lumières et un ou plusieurs volets. La carte propose quatre onglets, **Éclairage**, **Volets**, **Alarme** et **Détecteurs**. La simulation est désactivée à la première installation.

## Somfy et simulation (2.2.0)

La carte pilote une seule centrale. Choisissez Somfy dans **Reconfigurer**. La mise à jour retire le suivi d’Alarmo et le PIN de cette intégration. Le mode **Somfy + locale** devient **Actif · Somfy**. Alarmo et ses propres automatisations restent indépendants. Si vous aviez ajouté un bloc YAML `simulation_presence:` pour le suivi des deux centrales, retirez-le ainsi que le secret dédié s’il n’est plus utilisé.

- **Activation manuelle de la simulation** reste sous votre contrôle.
- **Activation automatique avec l'alarme** lance la simulation en mode Absence. Le voyant affiche **Active · Auto** et l’interrupteur manuel reste éteint. La sortie du mode Absence ou la désactivation du suivi met fin à la demande automatique. Les états intermédiaires et indisponibles conservent la dernière demande.
- Si l’interrupteur manuel est allumé, la simulation reste active même après désarmement. Pour arrêter la simulation pendant une absence, désactivez les deux demandes. Les notifications suivent uniquement les changements effectifs.
- Le switch `switch.simulation_presence` indique la demande manuelle. Son attribut `simulation_active` indique la demande globale. Lors de la première mise à jour, si le suivi était actif et la dernière position enregistrée était Absence, une simulation en cours est considérée comme automatique.

Chaque changement effectif de la simulation envoie une notification aux appareils cochés dans **Reconfigurer → Téléphones à notifier**. Elle précise si le changement provient de la centrale ou d’une commande Home Assistant. Aucune notification si la liste est vide.

Sur Android, les messages des détecteurs et le bouton **Tester la notification** utilisent la catégorie **Alarme**. Les activations et désactivations de la simulation utilisent **Présence**, y compris lorsque la simulation suit le mode Absence de Somfy. Chaque catégorie apparaît après réception de son premier message. Le son et le vibreur se règlent sur le téléphone. Les notifications de l’application Somfy restent indépendantes.

## Installation avec HACS

1. Dans **HACS → ⋮ → Dépôts personnalisés**, ajoutez `https://github.com/D-Salmon/home-assistant-presence` avec le type **Intégration**.
2. Recherchez **Simulation de présence** dans HACS et choisissez **Télécharger**. Si vous utilisiez le package YAML, désactivez-le et retirez-le avant le redémarrage.
3. Passez directement à l’étape 3 ci-dessous pour redémarrer Home Assistant, configurer les équipements et ajouter la carte.

## Installation manuelle et configuration

1. Dans GitHub, ouvrez **Code → Download ZIP** et décompressez l’archive. Si vous avez déjà la version YAML, désactivez la simulation et retirez son package avant de redémarrer pour éviter deux automatismes concurrents. Notez vos anciens horaires pour les reporter.
2. Copiez le dossier `custom_components/simulation_presence` dans `/config/custom_components/`. Vérifiez la présence de `/config/custom_components/simulation_presence/manifest.json`.
3. Redémarrez Home Assistant, puis ouvrez **Paramètres → Appareils et services → Ajouter une intégration → Simulation de présence**. Si elle n’apparaît pas, actualisez la page.
4. Choisissez six entités distinctes de type `light` ou `switch` (uniquement des interrupteurs qui pilotent un éclairage) pour la cuisine, le bureau, le couloir et les trois chambres. Sélectionnez les volets de type `cover` individuellement ou leur groupe. Évitez les groupes qui se chevauchent et excluez les portes de garage. Utilisez des volets avec retour d’état. Les administrateurs peuvent ensuite utiliser **Reconfigurer** en bas de la carte ou **⋮ → Reconfigurer** dans la fiche de l’intégration. Dépliez **Lumières de l’alerte** pour choisir les éclairages du test et de l’alarme. Les horaires sont conservés.
5. Actualisez la page après le redémarrage. Dans le tableau de bord, choisissez **Modifier → Ajouter une carte**, recherchez **Simulation de présence**, sélectionnez la carte puis enregistrez. Aucune ressource à déclarer et aucun YAML à copier. Les quatre onglets sont indépendants sur chaque écran.
6. Si la carte manque, rechargez la page sans cache et vérifiez que l’intégration est configurée. Réglez les horaires avant d’activer la simulation.

Les anciennes cartes restent compatibles. Pour remplacer une carte YAML existante, ajoutez la nouvelle puis retirez l’ancienne après vérification. Les fichiers [carte_presence.yaml](carte_presence.yaml) et [tableau_presence.yaml](tableau_presence.yaml) restent disponibles en option.

Les sélections et paramètres restent dans Home Assistant. La structure suit les [exigences HACS](https://www.hacs.xyz/docs/publish/integration/). Pour mettre à jour avec HACS, téléchargez la mise à jour et redémarrez Home Assistant.

## Fonctionnement

- La simulation reprend après redémarrage si elle était active. Quand elle est activée, elle commande les équipements dès la première évaluation puis chaque minute. Elle peut annuler une commande manuelle. L’arrêt laisse les équipements dans leur état courant.
- Une marge commune de 0 à 30 minutes fait varier les horaires chaque jour. L’ouverture et la fermeture restent au plus tôt à l’heure choisie, avec des réglages distincts du lundi au vendredi et du samedi au dimanche. Les horaires sont locaux, à la minute. Pour une marge de 15 minutes, chaque extinction varie de −15 à +15 minutes et chaque mouvement de volet de 0 à +15 minutes, dans les limites de la journée pour les volets.
- **Extinction · semaine** et **Extinction · week-end** suivent le jour où commence la soirée. Vendredi soir utilise la semaine, dimanche soir le week-end. Une extinction à 00 h 30 termine la soirée le lendemain, avec le même tirage et les mêmes intervalles. Choisissez une heure de nuit antérieure aux deux démarrages du matin. À la mise à jour, les deux horaires reprennent votre ancienne extinction.
- Cuisine le matin de 7 h à 8 h 30 en semaine, de 8 h à 9 h 30 le week-end, avant variation. Pendant le repas, l’éclairage peut démarrer plus tôt ou finir plus tard pour couvrir toute la durée demandée.
- Par défaut, la soirée commence après le coucher du soleil et au plus tôt à 18 h. Cuisine et bureau peuvent être allumés ensemble. Le couloir prend le relais quand les deux sont éteints. La fin de soirée vise 23 h. Le repas reste indépendant de la luminosité.
- De zéro à deux chambres à la fois, pendant 30 minutes à partir de l’ouverture puis le soir jusqu’à la fermeture ou l’extinction générale. La durée minimale du soir permet d’anticiper une fermeture précoce. Une nouvelle combinaison est choisie à chaque intervalle. Les limites dépendent du retour d’état réel des appareils.
- Des horaires incohérents suspendent les commandes. Corrigez les heures sur la carte. Vérifiez le comportement en votre présence avant de partir.

## Tester les lumières sans déclencher la sirène

Ouvrez **Alarme → Tester les lumières · 6 s**. Les lumières sélectionnées clignotent selon les durées choisies dans l’onglet Alarme. Réglez les deux durées à 0,5 s pour obtenir un cycle par seconde. Si la durée allumée dépasse les six secondes du test, le test se termine avant la première extinction. Le deuxième appui arrête le test. La restauration des états est demandée même si elle est désactivée pour les alarmes réelles. La simulation reprend ensuite si elle était active. Une vraie alerte est prioritaire. Le test ne commande ni la centrale ni la sirène. Évitez le test en présence de personnes photosensibles et vérifiez que les interrupteurs sélectionnés commandent uniquement des éclairages.

## Alarme Somfy Protect

Dans la fiche de l’intégration, ouvrez **⋮ → Reconfigurer** pour choisir la centrale et les éclairages de l’alerte. La centrale proposée est `alarm_control_panel.somfy_home_alarm_maison`. Dans **Lumières de l’alerte**, sélectionnez toutes les lumières à faire clignoter. Seules celles de cette liste participent à l’alerte. Si la liste est vide, les six lumières de la simulation sont utilisées. Après une mise à jour depuis la version 1.1.1, vérifiez votre sélection. Pour une mise à jour depuis la version 1.0, remplacez aussi la carte et redémarrez Home Assistant.

Dans **Outils de développement → États**, vérifiez que la centrale passe à `triggered` pendant une alerte puis quitte cet état à la fin. La durée dépend du retour de la centrale, qui peut différer de celle de la sirène. Seul le mode **Actif · Somfy** des détecteurs peut demander un déclenchement réel. Les boutons du bandeau permettent de commander la centrale.

L’onglet **Alarme** active le clignotement indépendamment de la simulation. Par défaut, il est désactivé. Lors du déclenchement, la simulation se suspend. Les lampes disponibles alternent ensemble, une seconde allumées et une seconde éteintes par défaut. Les délais réels dépendent des appareils. Sélectionnez des éclairages adaptés et évitez le clignotement en présence de personnes photosensibles.

À la sortie de cet état, y compris si la centrale devient indisponible, le clignotement s’arrête. La restauration tente de rétablir les états précédents si elle est activée. La simulation reprend ensuite selon l’horaire si son interrupteur est actif. Sans restauration, les lampes restent dans leur dernier état jusqu’à la prochaine commande. La capture des états est en mémoire et ne survit pas à un redémarrage durant l’alerte.

## Tester la notification des téléphones

Dans **Reconfigurer → Téléphones à notifier**, cochez les téléphones enregistrés dans l’application Companion, puis validez. Ouvrez **Détecteurs → Tester la notification**. Le bouton fonctionne même si les détecteurs et la simulation sont désactivés. Il envoie un seul message à chaque téléphone coché, sans commander la centrale, les lumières ni les volets. La carte confirme la demande d’envoi. Vérifiez la réception sur chaque appareil. Décochez tous les téléphones pour arrêter les notifications.

## Détecteurs supplémentaires

Les détecteurs sont désactivés à l’installation et à la mise à jour depuis la version 1.2.3. Ce réglage est indépendant de la simulation et de l’alerte lumineuse.

1. Dans **Détecteurs**, choisissez **Nuit → Modifier** ou **Absence → Modifier** avec un compte administrateur. Chaque bouton ouvre uniquement la liste du mode choisi. La carte propose les capteurs de mouvement, de présence et d’ouverture en fonction de leur classe ou, à défaut, de leur nom et identifiant. Les anciennes sélections hors filtre restent visibles avec la mention « à vérifier » pour pouvoir les retirer. Une liste vide ne déclenche rien. Un capteur peut figurer dans les deux listes.
2. Choisissez éventuellement un ou plusieurs téléphones enregistrés via l’application Companion (action `notify.mobile_app_…`). Enregistrez avec **Valider**. Dans les cartes YAML facultatives, utilisez **Reconfigurer** sur la fiche de l’intégration pour modifier les listes.
3. Réglez le délai de 0 à 60 secondes (10 secondes par défaut). Centrale désarmée, choisissez **Test nuit**, puis **Test absence**. Faites passer un capteur de repos à actif. Après le délai, la carte indique son nom et chaque téléphone choisi reçoit un message de test. Ces modes ne déclenchent pas la sirène.
4. **Actif · Somfy** autorise une demande réelle de déclenchement. Quand la centrale indique `armed_night`, seule la liste Nuit est active. Quand elle indique `armed_away`, seule la liste Absence est active. Les autres états ne déclenchent rien. Seul un passage de `off` à `on` lance le délai. Un capteur déjà actif à l’armement ne déclenche rien tant qu’il ne revient pas au repos puis à l’état actif.
5. Le premier événement démarre le délai. Le retour du capteur au repos ne l’annule pas. Le désarmement, un changement de mode, la modification du délai ou un redémarrage annulent la demande en attente. Aucun événement n’est rejoué après redémarrage. Après envoi, les demandes répétées sont bloquées 30 secondes tant que le mode reste inchangé.

La commande [alarm_trigger](https://www.home-assistant.io/integrations/alarm_control_panel/) dépend du support par la centrale, de la connexion et de la disponibilité de Home Assistant. Le message « Déclenchement demandé » ne confirme pas que la sirène a retenti. L’alerte lumineuse dépend du retour d’état `triggered`. Ce complément ne remplace pas les détecteurs natifs de la centrale.

## Vérification

Depuis la racine, lancez `python -m unittest discover -s tests`. Les tests couvrent le planning et les transitions de l’alarme avec des appareils simulés. Validez aussi le chargement, les commandes physiques et les retours d’état sur votre instance Home Assistant.

## Sirènes supplémentaires

Dans **Alarme → Sirènes supplémentaires → Modifier**, cochez une ou plusieurs sirènes d’intrusion dédiées (`siren.*`) capables de démarrer et de s’arrêter. N’utilisez pas les avertisseurs incendie. La liste est vide par défaut. Décochez tout pour désactiver cette fonction.

Si la centrale est en état `triggered` (y compris au chargement), les sirènes sélectionnées et éteintes sont commandées une fois par alerte, indépendamment de la simulation et du clignotement. Les tests de la carte ne les déclenchent pas. Une commande d’arrêt est envoyée à la sortie de cet état ou après 60 secondes. La durée est aussi transmise aux appareils qui la prennent en charge. Si Home Assistant ou le réseau tombe en panne, l’arrêt à distance ne peut être garanti. Privilégiez une limite autonome sur chaque sirène.
