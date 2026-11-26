// Remplacé par scripts/updater-manifest.mjs (lot 5) : adresses versionnées, lot complet obligatoire et notes de
// version exigées pour une publication. L'ancien appel (dossier des installeurs, dossier des signatures) ne suffit
// plus : il échoue explicitement plutôt que de produire un manifeste partiel ou à l'ancien format.
console.error(
  'latest-json.mjs est remplacé : node scripts/updater-manifest.mjs generate --dir <installeurs> --sigs <signatures> ' +
    '--notes-file notes-de-version/<version>.txt --publish <dossier updates> (voir MISES-A-JOUR.md).',
);
process.exit(1);
