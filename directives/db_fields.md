## data
- source: str
- title: str
- paywalled: bool
- keywords: list[str]
- summary: str
- url: str
- hash: str
- metadata: json
- published_at: datetime

## config
- key: str (Primary Key)
- value: jsonb

## domains
- domain: str (Primary Key)
- type: str ('skip' or 'pw')
- created_at: datetime
