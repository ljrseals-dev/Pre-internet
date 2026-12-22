# Source adapter contract

The SourceAdapter interface defines stable source identity, description, configuration validation, bounded page discovery, normalization, checkpoint output and health reporting. Implementations return SourcePage(records, checkpoint, complete). A checkpoint describes the next page and is committed in the same SQLite transaction as that page's metadata.

RFC Editor and Internet Archive are the first shared-contract adapters. RFC Editor reads the official XML index as one response and slices its stable result set by offset; this is replayable but not efficient incremental pagination. Internet Archive uses its official Advanced Search page parameter. Neither adapter acquires files.

Unknown rights remain unknown. Registry presence is not proof of implementation.
