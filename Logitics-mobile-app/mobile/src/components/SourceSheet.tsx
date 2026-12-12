import React from "react";
import { Modal, Pressable, ScrollView, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import type { Citation } from "../types";
import { Icon } from "./Icon";

interface SourceSheetProps {
  source: Citation | null;
  onClose: () => void;
}

export function SourceSheet({ source, onClose }: SourceSheetProps) {
  const insets = useSafeAreaInsets();

  return (
    <Modal
      visible={source !== null}
      transparent
      animationType="slide"
      onRequestClose={onClose}
    >
      <View className="flex-1 justify-end bg-[#0B2545]/45">
        <Pressable
          className="flex-1"
          onPress={onClose}
          accessibilityLabel="Dismiss source sheet"
        />

        {source && (
          <View
            testID="source-sheet"
            accessibilityViewIsModal
            accessibilityLabel={`Source details for ${source.title}`}
            className="max-h-[82%] rounded-t-[26px] bg-white px-5 pt-3"
            style={{ paddingBottom: Math.max(24, insets.bottom + 12) }}
          >
            <View className="h-1 w-10 self-center rounded-full bg-[#d6e1e2]" />

            <View className="mt-5 flex-row items-center justify-between">
              <View>
                <Text className="text-[11px] font-bold uppercase tracking-[1.5px] text-[#0c8f86]">
                  Reference
                </Text>
                <Text className="mt-1 text-[20px] font-bold tracking-tight text-[#0B2545]">
                  Source
                </Text>
              </View>

              <Pressable
                onPress={onClose}
                accessibilityRole="button"
                accessibilityLabel="Close source"
                className="h-9 w-9 items-center justify-center rounded-full bg-[#f1f5f5] active:opacity-75"
              >
                <Icon name="close" size={18} color="#526b75" />
              </Pressable>
            </View>

            <ScrollView
              className="mt-5"
              showsVerticalScrollIndicator={false}
            >
              <View className="rounded-2xl border border-[#e3ebed] p-4">
                <View className="flex-row items-start gap-3">
                  <View className="h-10 w-10 items-center justify-center rounded-xl bg-[#e8f7f5]">
                    <Icon name="document" size={20} color="#0c8f86" />
                  </View>

                  <View className="min-w-0 flex-1">
                    <Text className="text-[15px] font-bold leading-5 text-[#0B2545]">
                      {source.title}
                    </Text>
                    <Text className="mt-1 text-[12px] text-[#74878e]">
                      {source.reference}
                      {source.page !== null &&
                      source.page !== undefined &&
                      source.page !== ""
                        ? `${source.reference ? " · " : ""}Page ${source.page}`
                        : ""}
                    </Text>
                  </View>

                  <View className="rounded-full bg-[#eaf8f6] px-2.5 py-1">
                    <Text className="text-[10px] font-bold text-[#087b73]">
                      {source.jurisdiction}
                    </Text>
                  </View>
                </View>

                {source.snippet ? (
                  <View className="mt-4 rounded-xl bg-[#f5f8f8] px-4 py-3">
                    <Text className="text-[13px] leading-6 text-[#526b75]">
                      “{source.snippet}”
                    </Text>
                  </View>
                ) : null}
              </View>
            </ScrollView>

            <Pressable
              onPress={onClose}
              accessibilityRole="button"
              accessibilityLabel="Done"
              className="mt-4 items-center justify-center rounded-2xl bg-[#0B2545] px-4 py-3.5 active:bg-[#173f62]"
            >
              <Text className="text-[14px] font-bold text-white">Close</Text>
            </Pressable>
          </View>
        )}
      </View>
    </Modal>
  );
}
