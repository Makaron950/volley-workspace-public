# Deployment Checklist

## Google Cloud

- create project
- enable Cloud Run
- enable Cloud Run Jobs
- enable Cloud Storage
- enable Firestore
- enable Drive API

## Storage

- create clips bucket
- configure lifecycle rules
- keep bucket private

## Firestore

- create database
- create collections:
  - `sessions`
  - `clips`
  - `players`
  - `users`

## Drive

- create shared drive for staff
- create `INBOX` folder
- define naming convention for session folders

## Services

- deploy ingestion service
- deploy processor job image
- deploy portal service

## Security

- configure Google login
- map coach accounts to `admin`
- map athlete accounts to `player`
- restrict player reads to assigned `player_id`

## Processing Validation

- upload one test session
- verify `session_id` creation
- verify clip generation
- verify manifest upload
- verify player portal access
