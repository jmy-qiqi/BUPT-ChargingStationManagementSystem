import sys
from pathlib import Path

import uvicorn

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    uvicorn.run(app="app.main:app", host="0.0.0.0", port=8002)
    # , reload=True, log_level="trace"
    # for path in sys.path:
    #     print(path)
