import {DatabaseSync} from 'node:sqlite';
import {readFileSync,readdirSync} from 'node:fs';
import {dirname,join} from 'node:path';
export function localDatabase(path=':memory:',migrationPath='scripts/annotation-collection/drizzle/0000_initial.sql'){
 const sqlite=new DatabaseSync(path);sqlite.exec('PRAGMA foreign_keys=ON');
 // Preview applies the versioned migration once; production never runs DDL in handlers.
 const existed=Boolean(sqlite.prepare("SELECT name FROM sqlite_master WHERE name='annotation_responses'").get());
 sqlite.exec('CREATE TABLE IF NOT EXISTS _local_migrations (name TEXT PRIMARY KEY)');
 if(existed&&!sqlite.prepare('SELECT name FROM _local_migrations LIMIT 1').get())sqlite.prepare('INSERT INTO _local_migrations VALUES (?)').run('0000_initial.sql');
 for(const file of readdirSync(dirname(migrationPath)).filter(x=>/^\d{4}_.+\.sql$/.test(x)).sort()){
  if(sqlite.prepare('SELECT name FROM _local_migrations WHERE name=?').get(file))continue;
  sqlite.exec('BEGIN');try{sqlite.exec(readFileSync(join(dirname(migrationPath),file),'utf8'));sqlite.prepare('INSERT INTO _local_migrations VALUES (?)').run(file);sqlite.exec('COMMIT');}catch(e){sqlite.exec('ROLLBACK');throw e;}
 }
 const prepare=sql=>{let args=[];const statement=()=>sqlite.prepare(sql);return {bind(...values){args=values;return this;},async first(){return statement().get(...args)??null;},async all(){return {results:statement().all(...args)};},run(){return statement().run(...args);}};};
 return {prepare,async batch(statements){sqlite.exec('BEGIN');try{const result=statements.map(s=>s.run());sqlite.exec('COMMIT');return result;}catch(e){sqlite.exec('ROLLBACK');throw e;}},close:()=>sqlite.close(),sqlite};
}
