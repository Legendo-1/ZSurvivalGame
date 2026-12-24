using UnrealBuildTool;
public class HCCheckpoint : ModuleRules {
 public HCCheckpoint(ReadOnlyTargetRules target) : base(target) { PrivateDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "UnrealEd", "Landscape", "MeshDescription", "StaticMeshDescription", "ImageCore", "ImageWrapper", "Water", "RenderCore", "Foliage", "PhysicsCore", "BlueprintGraph", "AssetRegistry", "PCG" }); }
}
