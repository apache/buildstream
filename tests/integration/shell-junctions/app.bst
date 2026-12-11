kind: import
description: Parent element that depends on the junction's tool element
sources:
  - kind: local
    path: app.txt
depends:
  - junction: junction.bst
    filename: tool.bst
