using UnrealBuildTool;
public class HCPolish : ModuleRules {
 public HCPolish(ReadOnlyTargetRules target) : base(target) { PrivateDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "UnrealEd", "Landscape", "RenderCore", "Foliage", "Niagara", "NiagaraCore" }); }
}
