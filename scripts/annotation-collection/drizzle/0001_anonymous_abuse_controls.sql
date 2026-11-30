CREATE TABLE `annotation_browser_responses` (
	`browser_hash` text PRIMARY KEY NOT NULL,
	`response_id` text NOT NULL,
	`created_at` text NOT NULL
);
--> statement-breakpoint
CREATE TABLE `annotation_rate_limits` (
	`bucket_key` text NOT NULL,
	`bucket` integer NOT NULL,
	`hits` integer NOT NULL,
	`expires_at` integer NOT NULL,
	PRIMARY KEY(`bucket_key`, `bucket`)
);
--> statement-breakpoint
CREATE INDEX `annotation_rate_expiry_idx` ON `annotation_rate_limits` (`expires_at`);--> statement-breakpoint
ALTER TABLE `annotation_responses` ADD `pattern_hash` text;--> statement-breakpoint
CREATE INDEX `annotation_responses_pattern_idx` ON `annotation_responses` (`pattern_hash`);