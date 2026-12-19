# Remote notebooks

**VERIFIED** notebooks/colab.ipynb uses a tiny in-memory synthetic correction stream and the Python standard library. Its cells ran locally and printed a 2,000 Wh total and an identical replay. It has no imports from this repo or cloud credentials.

**NEEDS-DEVICE-CHECK** Open that file and choose Select Kernel → Colab → Auto Connect. Use the Google sign-in window and inspect the kernel label before Shift+Enter. Run the cells in order on a CPU runtime. Choose the repository .venv again when you return to notebooks/explore.ipynb.

**NEEDS-DEVICE-CHECK** The remote filesystem is separate from C:\ds. Generate synthetic inputs inside the remote kernel. Save the notebook to the local workspace. Export any runtime-only output before disconnecting. Reconnect and rerun the cells to recover a clean exercise.

**NEEDS-DEVICE-CHECK** The supplied Colab manifest describes variable quotas, approximately 30–90 minutes of idle time and a typical upper session length near 12 hours. These are planning estimates. Check the actual runtime and entitlement. A paid account is not assumed.

**NEEDS-DEVICE-CHECK** The extension has no native userdata-secrets editor or Drive mount UI in the supplied manifest. For this exercise use neither. If a later authorised lab needs a key, configure Colab Secrets in Google's notebook UI and use google.colab.userdata.get only if that runtime supports it. Otherwise use a provider login or a temporary getpass prompt, avoid printing values and disconnect afterward. Never paste credentials into cells, outputs or Git.

**NEEDS-DEVICE-CHECK** For optional Drive persistence, the snippet only inserts code. Run the provider's drive.mount('/content/drive') flow from google.colab after reviewing access. If unsupported, keep the lab self-contained and use the provider's authorised transfer flow for synthetic files. Avoid granting unnecessary Drive access. [Google's extension](https://marketplace.visualstudio.com/items?itemName=Google.colab)
