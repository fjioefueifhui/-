AQU STORE — Windows EXE build

This project builds Aqu Store.exe on a Windows GitHub Actions runner.
Python is used by the build runner only. It is NOT required on the computer
where the finished Aqu Store.exe is run.

HOW TO GET THE EXE
1. Create a GitHub account if you do not already have one.
2. Create a new repository, e.g. aqu-store.
3. Upload all files and folders from this ZIP to the repository.
   IMPORTANT: keep .github/workflows/build.yml in that exact folder path.
4. Open the repository's Actions tab.
5. Select "Build Aqu Store for Windows", then click "Run workflow".
   (A push to main also starts a build automatically.)
6. When the run finishes successfully, open it and download the
   "Aqu-Store-Windows" artifact.
7. Extract the downloaded artifact ZIP. Run "Aqu Store.exe".

FIRST RUN / WINDOWS SECURITY
- Windows SmartScreen may show a warning because this is an unsigned,
  independently built application. Only run it if you trust the source.
- Do not delete the accompanying aqu_store_config.json; it stores defaults.
- The application is unofficial and is not affiliated with ROB RUN or Steam.

LIMITATIONS
Some menu entries are placeholders because they require official game APIs
or integrations. The crosshair and the other implemented Windows utilities
are described in the app itself.
