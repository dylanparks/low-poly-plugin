// Up to four pictures over each other with torn borders: the BLEND contract in the docstring of lowpoly/terrain.py, line for line, in display values as the preview does it.
// COLOR: weights of layers 2, 3, 4 and wetness (plain numbers). TEXCOORD0: metres / 4, v downward as in the file. TEXCOORD1: the place in the file's world metres, right-handed.
Shader "Lowpoly/Ground"
{
    Properties
    {
        [MainTexture] _Layer0 ("Layer 1, the undermost", 2D) = "white" {}
        [NoScaleOffset] _Layer1 ("Layer 2", 2D) = "white" {}
        [NoScaleOffset] _Layer2 ("Layer 3", 2D) = "white" {}
        [NoScaleOffset] _Layer3 ("Layer 4", 2D) = "white" {}
        [NoScaleOffset] _Height1 ("Height of layer 2", 2D) = "linearGrey" {}
        [NoScaleOffset] _Height2 ("Height of layer 3", 2D) = "linearGrey" {}
        [NoScaleOffset] _Height3 ("Height of layer 4", 2D) = "linearGrey" {}
        [NoScaleOffset] _Noise ("Noise", 2D) = "linearGrey" {}
        [NoScaleOffset] _Drift ("Drift", 2D) = "linearGrey" {}
        _Tile ("Metres a picture, by layer", Vector) = (4, 4, 4, 4)
        _Blend ("s, k, m, drift", Vector) = (0.025, 0.3333, 0.1, 0.08)
        _Reach ("Noise metres, drift metres, wet", Vector) = (16, 64, 0.68, 0)
        _Lean ("Noise lean", Vector) = (0.924, 0.383, 0, 0)
        _Layers ("How many layers", Float) = 4
        [Toggle] _Plain ("No light (to compare pictures)", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "RenderType" = "Opaque" "Queue" = "Geometry" }
        HLSLINCLUDE
        #include "LowpolyLit.hlsl"
        TEXTURE2D(_Layer0); TEXTURE2D(_Layer1); TEXTURE2D(_Layer2); TEXTURE2D(_Layer3); TEXTURE2D(_Height1); TEXTURE2D(_Height2); TEXTURE2D(_Height3); TEXTURE2D(_Noise); TEXTURE2D(_Drift); SAMPLER(sampler_Layer0); SAMPLER(sampler_Noise);
        CBUFFER_START(UnityPerMaterial)
        float4 _Layer0_ST, _Tile, _Blend, _Reach, _Lean; float _Layers, _Plain;
        CBUFFER_END
        struct Corner { float4 position : POSITION; float3 normal : NORMAL; float2 uv : TEXCOORD0; float3 place : TEXCOORD1; float4 weight : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
        struct Point { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; float3 positionWS : TEXCOORD1; half3 normalWS : TEXCOORD2; float4 weight : TEXCOORD3; float3 place : TEXCOORD4; half fog : TEXCOORD5; };
        Point Put(Corner v)
        {
            Point o = (Point)0; UNITY_SETUP_INSTANCE_ID(v); o.positionWS = TransformObjectToWorld(v.position.xyz); o.positionCS = TransformWorldToHClip(o.positionWS); o.normalWS = TransformObjectToWorldNormal(v.normal);
            o.uv = v.uv; o.weight = v.weight; o.place = v.place; o.fog = ComputeFogFactor(o.positionCS.z); return o;
        }
        ENDHLSL
        Pass
        {
            Name "Forward" Tags { "LightMode" = "UniversalForwardOnly" }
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
            float2 Down(float2 q) { return float2(q.x, -q.y); }                                                      // the file counts v from the top
            float3 Over(float3 c, float3 layer, float height, float w, float n) { float e = smoothstep(0.5 - _Blend.x, 0.5 + _Blend.x, w + _Blend.y * (n - 0.5) + _Blend.z * (height - 0.5)); return lerp(c, layer, e); }
            half4 Paint(Point i) : SV_Target
            {
                float2 m = i.uv * 4; float3 p = i.place; float4 w = i.weight;
                float3 N = SAMPLE_TEXTURE2D(_Noise, sampler_Noise, Down(float2(p.x + _Lean.x * p.y, p.z + _Lean.y * p.y) / _Reach.x)).rgb;
                float2 a = Down(m / _Tile.y), b = Down(m / _Tile.z), d = Down(m / _Tile.w);
                float3 c = ToDisplay(SAMPLE_TEXTURE2D(_Layer0, sampler_Layer0, Down(m / _Tile.x)).rgb);
                float3 l1 = ToDisplay(SAMPLE_TEXTURE2D(_Layer1, sampler_Layer0, a).rgb), l2 = ToDisplay(SAMPLE_TEXTURE2D(_Layer2, sampler_Layer0, b).rgb), l3 = ToDisplay(SAMPLE_TEXTURE2D(_Layer3, sampler_Layer0, d).rgb);
                if (_Layers > 1.5) c = Over(c, l1, SAMPLE_TEXTURE2D(_Height1, sampler_Layer0, a).r, w.r, N.r);
                if (_Layers > 2.5) c = Over(c, l2, SAMPLE_TEXTURE2D(_Height2, sampler_Layer0, b).r, w.g, N.g);
                if (_Layers > 3.5) c = Over(c, l3, SAMPLE_TEXTURE2D(_Height3, sampler_Layer0, d).r, w.b, N.b);
                c *= 1 + _Blend.w * (2 * SAMPLE_TEXTURE2D(_Drift, sampler_Noise, Down(p.xz / _Reach.y)).r - 1);
                c *= lerp(1, _Reach.z, smoothstep(0.4, 0.6, w.a + _Blend.y * (N.r - 0.5)));
                c = FromDisplay(saturate(c)); if (_Plain > 0.5) return half4(c, 1);
                return Lit(c, 1, i.positionWS, i.normalWS, i.positionCS, i.fog);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster" Tags { "LightMode" = "ShadowCaster" }
            ZWrite On ColorMask 0
            HLSLPROGRAM
            #pragma vertex Cast
            #pragma fragment Leave
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            Point Cast(Corner v) { Point o = Put(v); o.positionCS = ShadowPosition(o.positionWS, o.normalWS); return o; }
            half4 Leave(Point p) : SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode" = "DepthOnly" }
            ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex Put
            #pragma fragment Leave
            half4 Leave(Point p) : SV_Target { return p.positionCS.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode" = "DepthNormalsOnly" }
            ZWrite On
            HLSLPROGRAM
            #pragma vertex Put
            #pragma fragment Leave
            half4 Leave(Point p) : SV_Target { return half4(normalize(p.normalWS), 0); }
            ENDHLSL
        }
    }
    Fallback Off
}
