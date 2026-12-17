import {sqliteTable,text,integer,primaryKey,index} from 'drizzle-orm/sqlite-core';
export const responses=sqliteTable('annotation_responses',{
 id:text('id').primaryKey(),tokenHash:text('token_hash').notNull(),revision:integer('revision').notNull(),operationId:text('operation_id').notNull(),sourceSha256:text('source_sha256').notNull(),reviewJson:text('review_json').notNull(),completedJson:text('completed_json').notNull(),answeredCount:integer('answered_count').notNull(),createdAt:text('created_at').notNull(),updatedAt:text('updated_at').notNull(),patternHash:text('pattern_hash')
},table=>[index('annotation_responses_pattern_idx').on(table.patternHash)]);
export const revisions=sqliteTable('annotation_revisions',{
 responseId:text('response_id').notNull().references(()=>responses.id),revision:integer('revision').notNull(),reviewJson:text('review_json').notNull(),completedJson:text('completed_json').notNull(),savedAt:text('saved_at').notNull()
},table=>[primaryKey({columns:[table.responseId,table.revision]})]);

export const rateLimits=sqliteTable('annotation_rate_limits',{
 bucketKey:text('bucket_key').notNull(),bucket:integer('bucket').notNull(),hits:integer('hits').notNull(),expiresAt:integer('expires_at').notNull()
},table=>[primaryKey({columns:[table.bucketKey,table.bucket]}),index('annotation_rate_expiry_idx').on(table.expiresAt)]);
export const browserResponses=sqliteTable('annotation_browser_responses',{
 browserHash:text('browser_hash').primaryKey(),responseId:text('response_id').notNull(),createdAt:text('created_at').notNull()
});
