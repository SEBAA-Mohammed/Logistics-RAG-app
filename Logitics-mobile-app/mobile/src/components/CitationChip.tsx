import React from "react";
import { Pressable, Text } from "react-native";
import type { Citation } from "../types";

interface CitationChipProps {
  citation: Citation;
  index: number;
  onPress: (citation: Citation) => void;
}

export function CitationChip({ citation, index, onPress }: CitationChipProps) {
  return (
    <Pressable
      testID="citation-chip"
      onPress={() => onPress(citation)}
      accessibilityRole="button"
      accessibilityLabel={`Open source ${index + 1}: ${citation.title}`}
      className="rounded-full border border-[#b7dcd8] bg-white px-2.5 py-1 active:bg-[#e8f7f5]"
    >
      <Text className="text-[11px] font-bold text-[#087b73]">
        [{index + 1}]
      </Text>
    </Pressable>
  );
}
