# Dateispezifikation
Version 0.1

## Pflichtfelder im YAML-Frontmatter

```yaml
---
id: verb.completare
type: verb
italian: completare
german:
  - abschließen
frequency: 3
level: A2
status: active
tags:
  - projekt
---
```

## Erlaubte Typen

- `noun`
- `verb`
- `adjective`
- `phrase`
- `grammar`
- `theme`
- `status`

## Optionale Felder

```yaml
gender: masculine
article: il
plural: le braccia
principal_forms:
  present: faccio
  participle: fatto
  past: ho fatto
related:
  - noun.modifica
see_also:
  - verb.cambiare
note: kurze Ausnahme oder Regel
mnemonic: echte Merkhilfe
```

## IDs

Schema: `<type>.<slug>`

Beispiele:

- `verb.completare`
- `noun.riunione`
- `phrase.grazie-per-il-tuo-lavoro`
- `grammar.il-lo-l-apostrofo`

IDs sind dauerhaft stabil.

## Markdown-Inhalt

Nach dem Frontmatter folgen:

1. Überschrift
2. Bedeutung
3. Besonderheiten, nur falls vorhanden
4. genau ein kurzer Beispielsatz, wenn sinnvoll
5. optionale Querverweise

Leere Abschnitte werden weggelassen.
