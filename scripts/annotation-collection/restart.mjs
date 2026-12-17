// Inspection link: fresh in-memory answers; never read or flush the real respondent outbox.
$('storage-status').textContent = '確認用：回答は保存・送信されません';
$('sharing-notice').textContent = '画面確認用です。開くたびに例題から始まります。回答は保存・集計されません。';
$('finish-sharing-info').textContent = '確認用の回答です。サーバーへの送信は行いません。';
for (const id of ['export-top', 'export', 'copy', 'new-review']) $(id).hidden = true;
$('load').closest('details').hidden = true;
$('blind').closest('label').hidden = true;
