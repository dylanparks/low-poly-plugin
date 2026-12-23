// What both shaders share: the light, and the way between display values (in which the pictures are drawn and mixed) and the project's own.
#ifndef LOWPOLY_LIT
#define LOWPOLY_LIT
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

half3 ToDisplay(half3 c)
{
#ifdef UNITY_COLORSPACE_GAMMA
    return c;
#else
    return LinearToSRGB(c);
#endif
}

half3 FromDisplay(half3 c)
{
#ifdef UNITY_COLORSPACE_GAMMA
    return c;
#else
    return SRGBToLinear(c);
#endif
}

// matt, lit by the main light with shadows, the others, and the ambient probe
half4 Lit(half3 albedo, half alpha, float3 positionWS, half3 normalWS, float4 positionCS, half fog)
{
    InputData i = (InputData)0;
    i.positionWS = positionWS; i.positionCS = positionCS; i.normalWS = normalize(normalWS); i.viewDirectionWS = GetWorldSpaceNormalizeViewDir(positionWS);
    i.shadowCoord = TransformWorldToShadowCoord(positionWS); i.fogCoord = fog; i.bakedGI = SampleSH(i.normalWS); i.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(positionCS); i.shadowMask = half4(1, 1, 1, 1);
    SurfaceData s = (SurfaceData)0;
    s.albedo = albedo; s.alpha = alpha; s.occlusion = 1; s.normalTS = half3(0, 0, 1);
    half4 c = UniversalFragmentBlinnPhong(i, s);
    c.rgb = MixFog(c.rgb, fog); c.a = alpha; return c;
}

float3 _LightDirection, _LightPosition;
float4 ShadowPosition(float3 positionWS, float3 normalWS)
{
#if _CASTING_PUNCTUAL_LIGHT_SHADOW
    float3 l = normalize(_LightPosition - positionWS);
#else
    float3 l = _LightDirection;
#endif
    return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(positionWS, normalWS, l)));
}
#endif
