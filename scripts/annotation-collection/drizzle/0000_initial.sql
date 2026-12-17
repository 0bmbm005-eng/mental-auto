CREATE TABLE `annotation_responses` (
	`id` text PRIMARY KEY NOT NULL,
	`token_hash` text NOT NULL,
	`revision` integer NOT NULL,
	`operation_id` text NOT NULL,
	`source_sha256` text NOT NULL,
	`review_json` text NOT NULL,
	`completed_json` text NOT NULL,
	`answered_count` integer NOT NULL,
	`created_at` text NOT NULL,
	`updated_at` text NOT NULL
);
--> statement-breakpoint
CREATE TABLE `annotation_revisions` (
	`response_id` text NOT NULL,
	`revision` integer NOT NULL,
	`review_json` text NOT NULL,
	`completed_json` text NOT NULL,
	`saved_at` text NOT NULL,
	PRIMARY KEY(`response_id`, `revision`),
	FOREIGN KEY (`response_id`) REFERENCES `annotation_responses`(`id`) ON UPDATE no action ON DELETE no action
);
