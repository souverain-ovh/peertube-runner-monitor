// Règles explicites pour les scripts classiques chargés par index.html.
// Aucun environnement Node ni variable globale implicite dans le navigateur.
export default [
  {
    files: ['web/runner.js', 'web/i18n.js'],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: 'script',
      globals: {
        AbortSignal: 'readonly',
        Blob: 'readonly',
        TextDecoder: 'readonly',
        document: 'readonly',
        localStorage: 'readonly',
        Option: 'readonly',
        URL: 'readonly',
        fetch: 'readonly',
        clearTimeout: 'readonly',
        setTimeout: 'readonly',
        setInterval: 'readonly',
      },
    },
    linterOptions: { reportUnusedDisableDirectives: 'error' },
    rules: {
      'no-undef': 'error',
      'no-unused-vars': ['error', { caughtErrors: 'none' }],
      'no-empty': ['error', { allowEmptyCatch: true }],
      'no-eval': 'error',
      'no-implied-eval': 'error',
      'no-new-func': 'error',
      'no-dupe-keys': 'error',
      'no-unreachable': 'error',
      'no-unsafe-finally': 'error',
      eqeqeq: 'error',
    },
  },
  {
    files: ['web/i18n.js'],
    rules: {
      // Cette constante est consommée par runner.js dans le même document.
      'no-unused-vars': ['error', { varsIgnorePattern: '^TRANSLATIONS$' }],
    },
  },
  {
    files: ['web/runner.js'],
    languageOptions: { globals: { TRANSLATIONS: 'readonly' } },
  },
];
