SET NOCOUNT ON;

USE $(DATABASE);
GO

:r load/load_staging_data.sql

:r load/load_core_tables.sql

GO
