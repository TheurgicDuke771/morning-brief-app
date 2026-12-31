# 0002. ONNX Runtime for on-device models

- **Status:** accepted
- **Date:** 2026-12-31

## Context

Smart mode runs embedding models on the device. The candidates were ONNX Runtime and LiteRT.

## Decision

ONNX Runtime on every platform: its Swift package on Apple, `onnxruntime-android` on Android, and its Java package for the later desktop app. Every model on the lists ships as ONNX (int8, or int4 for EmbeddingGemma 2).

## Consequences

One model format for all platforms. Tokenizers should be built into the ONNX graph with onnxruntime-extensions if that works on both platforms; this is checked in the milestone 4 benchmark. ONNX Runtime upgrades happen in both apps together.
