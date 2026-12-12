import React from "react";
import { Pressable, Text, View } from "react-native";
import type { SuggestionItem } from "../types";
import { Icon } from "./Icon";

const SUGGESTIONS: SuggestionItem[] = [
  { icon: "document", text: "Documents needed to import goods into Morocco" },
  { icon: "container", text: "Who pays demurrage if a container is delayed?" },
  { icon: "truck", text: "Conditions to become a road carrier" },
  { icon: "hazard", text: "Rules for transporting dangerous goods" },
];

interface SuggestionChipsProps {
  onSelect: (question: string) => void;
}

export function SuggestionChips({ onSelect }: SuggestionChipsProps) {
  return (
    <View className="flex-1 justify-between pb-4 pt-8">
      <View>
        <View className="h-12 w-12 items-center justify-center rounded-2xl bg-[#e8f7f5]">
          <Icon name="spark" size={24} color="#0c8f86" />
        </View>

        <Text className="mt-6 text-[11px] font-bold uppercase tracking-[1.8px] text-[#0c8f86]">
          Your logistics companion
        </Text>

        <Text className="mt-2 text-[28px] font-bold leading-[33px] tracking-tight text-[#0B2545]">
          How can I help{"\n"}you today?
        </Text>

        <Text className="mt-3 max-w-[310px] text-[14px] leading-6 text-[#647782]">
          Ask a question about customs, maritime or road transport regulations.
        </Text>

        <View className="mt-8">
          <View className="mb-3 flex-row items-center gap-2">
            <Text className="text-[11px] font-bold uppercase tracking-[1.5px] text-[#819199]">
              Try asking
            </Text>
            <View className="h-px flex-1 bg-[#e9eff0]" />
          </View>

          <View className="gap-2">
            {SUGGESTIONS.map((item) => (
              <Pressable
                key={item.text}
                testID="suggestion-chip"
                onPress={() => onSelect(item.text)}
                accessibilityRole="button"
                accessibilityLabel={item.text}
                className="min-h-[53px] flex-row items-center gap-3 rounded-2xl border border-[#e3ebed] bg-white px-3.5 py-2.5 active:border-[#13A89E] active:bg-[#f6fbfa]"
              >
                <View className="h-8 w-8 items-center justify-center rounded-xl bg-[#f0f6f6]">
                  <Icon name={item.icon} size={17} color="#168e87" />
                </View>

                <Text className="flex-1 text-[13px] font-medium leading-[18px] text-[#284251]">
                  {item.text}
                </Text>

                <Icon name="arrow" size={16} color="#9aabad" />
              </Pressable>
            ))}
          </View>
        </View>
      </View>
    </View>
  );
}
