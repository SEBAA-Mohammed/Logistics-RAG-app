import React from "react";
import { Text, View } from "react-native";
import type { ChatMessage, Citation } from "../types";
import { CitationChip } from "./CitationChip";
import { Icon } from "./Icon";

interface MessageBubbleProps {
  message: ChatMessage;
  onSelectSource: (citation: Citation) => void;
}

export function MessageBubble({ message, onSelectSource }: MessageBubbleProps) {
  if (message.role === "user") {
    return (
      <View className="flex-row justify-end">
        <View
          testID="message-user"
          accessibilityLabel={message.text}
          className="max-w-[85%] rounded-2xl rounded-br-md bg-[#0B2545] px-4 py-3"
        >
          <Text className="text-[14px] leading-6 text-white">
            {message.text}
          </Text>
        </View>
      </View>
    );
  }

  const citations = message.citations ?? [];
  const isUngrounded = message.grounded === false;

  return (
    <View className="flex-row items-start gap-2.5">
      <View className="h-8 w-8 items-center justify-center rounded-xl bg-[#e8f7f5]">
        <Icon name="spark" size={17} color="#0c8f86" />
      </View>

      <View className="min-w-0 max-w-[85%] flex-1">
        <Text className="mb-1.5 pl-1 text-[11px] font-semibold text-[#71838b]">
          Logistics Assistant
        </Text>

        <View
          testID="message-assistant"
          accessibilityLabel={message.text}
          className="rounded-2xl rounded-tl-md bg-[#f1f5f5] px-4 py-3"
        >
          <Text className="text-[14px] leading-6 text-[#29434f]">
            {message.text}
          </Text>

          {isUngrounded && (
            <View className="mt-3 rounded-xl bg-[#fff5df] px-3 py-2">
              <Text className="text-[12px] font-medium leading-5 text-[#805914]">
                Not found in the indexed documents.
              </Text>
            </View>
          )}

          {citations.length > 0 && (
            <View className="mt-3 flex-row flex-wrap items-center gap-1.5 border-t border-[#dfe8e8] pt-3">
              <Text className="mr-1 text-[11px] font-semibold text-[#738891]">
                Sources
              </Text>
              {citations.map((citation, index) => (
                <CitationChip
                  key={`${citation.title}-${citation.reference}-${index}`}
                  citation={citation}
                  index={index}
                  onPress={onSelectSource}
                />
              ))}
            </View>
          )}
        </View>
      </View>
    </View>
  );
}
