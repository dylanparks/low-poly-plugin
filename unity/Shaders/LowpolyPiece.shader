// A picture that may be tinted a copy at a time, cut out by its alpha, and faded by a pattern of dots.
// Tint, the formula of scn_materials.recolour in display values: light = brightness of the picture / brightness of the slot's drawn colour; colour = lerp(picture, light * wanted, mask).
// _WantN is wanted / that brightness (rgb) and 1 (a), written by LowpolyPiece; _PickN the mask's channel, or (0, 0, 0, 1): everywhere.
Shader "Lowpoly/Piece"
{
    Properties
    {
        [MainTexture] _BaseMap ("Picture", 2D) = "white" {}
        _BaseColor ("Colour over it", Color) = (1, 1, 1, 1)
        [NoScaleOffset] _TintMask ("Tint mask", 2D) = "black" {}
        _Cutoff ("Alpha cutoff (0: opaque)", Range(0, 1)) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
        [HideInInspector] _SrcBlend ("Src", Float) = 1
        [HideInInspector] _DstBlend ("Dst", Float) = 0
        [HideInInspector] _ZWrite ("Depth", Float) = 1
        _Fade ("Fade (1: all there)", Range(0, 1)) = 1
        [HideInInspector] _Want0 ("Want 0", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Want1 ("Want 1", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Want2 ("Want 2", Vector) = (0, 0, 0, 0)
        [HideInInspector] _Pick0 ("Pick 0", Vector) = (1, 0, 0, 0)
        [HideInInspector] _Pick1 ("Pick 1", Vector) = (0, 1, 0, 0)
        [HideInInspector] _Pick2 ("Pick 2", Vector) = (0, 0, 1, 0)
        [Toggle] _Plain ("No light (to compare pictures)", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" }
        HLSLINCLUDE
        #include "LowpolyLit.hlsl"
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap); TEXTURE2D(_TintMask); SAMPLER(sampler_TintMask);
        CBUFFER_START(UnityPerMaterial)
        float4 _BaseMap_ST, _BaseColor, _Want0, _Want1, _Want2, _Pick0, _Pick1, _Pick2; float _Cutoff, _Cull, _SrcBlend, _DstBlend, _ZWrite, _Fade, _Plain;
        CBUFFER_END

        struct Corner { float4 position : POSITION; float3 normal : NORMAL; float2 uv : TEXCOORD0; half4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
        struct Point { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; float3 positionWS : TEXCOORD1; half3 normalWS : TEXCOORD2; half4 color : TEXCOORD3; half fog : TEXCOORD4; UNITY_VERTEX_INPUT_INSTANCE_ID UNITY_VERTEX_OUTPUT_STEREO };

        Point Put(Corner v)
        {
            Point o = (Point)0; UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
            o.positionWS = TransformObjectToWorld(v.position.xyz); o.positionCS = TransformWorldToHClip(o.positionWS); o.normalWS = TransformObjectToWorldNormal(v.normal); o.uv = v.uv; o.color = v.color; o.fog = ComputeFogFactor(o.positionCS.z); return o;
        }
        // a 4 x 4 ordered pattern: the pixels a fading piece leaves out
        float Two(float2 a) { return 2 * a.x + 3 * a.y - 4 * a.x * a.y; }
        void Thin(float2 pixel) { float2 c = fmod(floor(pixel), 4), h = floor(c / 2); clip(_Fade - (4 * Two(c - 2 * h) + Two(h) + 0.5) / 16 - 1e-5); }
        half4 Picture(float2 uv) { half4 t = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv); clip(t.a - _Cutoff); return t; }
        ENDHLSL

        Pass
        {
            Name "Forward" Tags { "LightMode" = "UniversalForwardOnly" }
            Cull [_Cull] Blend [_SrcBlend] [_DstBlend] ZWrite [_ZWrite]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Put
            #pragma fragment Paint
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            half3 Tint(half3 a, float4 want, float4 pick, half3 mask) { return want.a < 0.5 ? a : lerp(a, saturate(dot(a, half3(0.299, 0.587, 0.114)) * want.rgb), pick.a > 0.5 ? 1 : dot(mask, pick.rgb)); }
            half4 Paint(Point p) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(p); Thin(p.positionCS.xy); half4 t = Picture(p.uv); half3 a = ToDisplay(t.rgb);
                if (_Want0.a + _Want1.a + _Want2.a > 0.5) { half3 m = SAMPLE_TEXTURE2D(_TintMask, sampler_TintMask, p.uv).rgb; a = Tint(a, _Want0, _Pick0, m); a = Tint(a, _Want1, _Pick1, m); a = Tint(a, _Want2, _Pick2, m); }
                a = FromDisplay(a * p.color.rgb) * _BaseColor.rgb; if (_Plain > 0.5) return half4(a, 1);
                return Lit(a, _ZWrite > 0.5 ? 1 : t.a * _BaseColor.a, p.positionWS, p.normalWS, p.positionCS, p.fog);             // the stored normal on both sides of a leaf
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode" = "ShadowCaster" }
            Cull [_Cull] ZWrite On ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Cast
            #pragma fragment Leave
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            Point Cast(Corner v) { Point o = Put(v); o.positionCS = ShadowPosition(o.positionWS, o.normalWS); return o; }
            half4 Leave(Point p) : SV_Target { Picture(p.uv); return 0; }                                           // a fading piece keeps its whole shadow
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode" = "DepthOnly" }
            Cull [_Cull] ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Put
            #pragma fragment Leave
            #pragma multi_compile_instancing
            half4 Leave(Point p) : SV_Target { UNITY_SETUP_INSTANCE_ID(p); Thin(p.positionCS.xy); Picture(p.uv); return p.positionCS.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode" = "DepthNormalsOnly" }
            Cull [_Cull] ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Put
            #pragma fragment Leave
            #pragma multi_compile_instancing
            half4 Leave(Point p) : SV_Target { UNITY_SETUP_INSTANCE_ID(p); Thin(p.positionCS.xy); Picture(p.uv); return half4(normalize(p.normalWS), 0); }
            ENDHLSL
        }
    }
    Fallback Off
}
