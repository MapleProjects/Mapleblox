#ifndef MOCKTAIL_TESTS_VULKAN_ICD_FIXTURE_H_
#define MOCKTAIL_TESTS_VULKAN_ICD_FIXTURE_H_

#include <unistd.h>

#include <filesystem>
#include <fstream>
#include <string>

namespace mocktail {
namespace test {

// The runtime picks its graphics backend from the host: direct Vulkan when the
// host exposes an ICD manifest plus a loader, OpenGL otherwise. CI runners have
// no Vulkan driver, so a test that leaves the probe unpinned resolves to OpenGL
// there and to Vulkan on a developer machine.
//
// Pinning VK_DRIVER_FILES to a manifest that exists makes the decision
// deterministic without depending on what the machine has installed. It is the
// Vulkan loader's own override, so the runtime honours it exactly as it would
// honour a user's pinned driver list.
inline const std::string& PinnedVulkanIcdPath() {
  static const std::string path = [] {
    const std::filesystem::path manifest =
        std::filesystem::temp_directory_path() /
        ("mapleblox-test-icd-" + std::to_string(::getpid()) + ".json");
    std::ofstream out(manifest);
    out << "{\"ICD\":{\"api_version\":\"1.3.0\"}}\n";
    return manifest.string();
  }();
  return path;
}

// A manifest path that does not exist, which is how the Vulkan loader itself is
// told there is no driver.
inline const std::string& MissingVulkanIcdPath() {
  static const std::string path =
      (std::filesystem::temp_directory_path() /
       ("mapleblox-test-no-icd-" + std::to_string(::getpid()) + ".json"))
          .string();
  return path;
}

}  // namespace test
}  // namespace mocktail

#endif  // MOCKTAIL_TESTS_VULKAN_ICD_FIXTURE_H_
