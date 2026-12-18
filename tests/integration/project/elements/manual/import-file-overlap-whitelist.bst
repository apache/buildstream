kind: import

sources:
- kind: local
  path: files/import-source

public:
  bst:
    overlap-whitelist:
      - /test.txt
      - /subdir/test.txt
