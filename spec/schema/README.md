# Database schema

SQL migrations shared by both apps, numbered in order: `0001_init.sql`, `0002_….sql`. Each app runs them through its own migration code (GRDB on Apple, Room's `execSQL` on Android).

`expected.sql` is the schema after all migrations. Both apps' tests build a fresh database, dump its schema and compare it with this file.

The first migration comes in milestone 2.
