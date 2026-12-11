"""Compatibility entry point for the retained YOLO + OCR worker."""

from switchgear.extraction_comparison import SOURCE_HASH, local_inputs, main, run_method

__all__ = ["SOURCE_HASH", "local_inputs", "run_method"]

if __name__ == "__main__":
    main()
