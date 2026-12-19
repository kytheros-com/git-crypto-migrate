// One operation per process. Use Node's exported OpenSSL, no separate libcrypto.
#include <node/node_api.h>
#include <openssl/cms.h>
#include <openssl/err.h>
#include <openssl/x509.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr,"failed: %s\n",#x); \
    ERR_print_errors_fp(stderr); _Exit(1); } } while (0)

NAPI_MODULE_INIT() {
    const char *alg = getenv("LAB_GENERATE");
    unsigned char buf[65537];
    size_t n = fread(buf, 1, sizeof(buf), stdin);
    CHECK(n && n < sizeof(buf) && feof(stdin) && !ferror(stdin));
    fprintf(stderr,"%s\n", OpenSSL_version(OPENSSL_VERSION));
    BIO *data = BIO_new_mem_buf(buf, (int)n);
    unsigned flags = CMS_BINARY | CMS_DETACHED;
    CHECK(data);
    CMS_ContentInfo *cms;
    X509 *cert;
    if (alg) {
        EVP_PKEY_CTX *ctx = EVP_PKEY_CTX_new_from_name(NULL, alg, NULL);
        EVP_PKEY *key = NULL;
        CHECK(ctx && EVP_PKEY_keygen_init(ctx)>0 && EVP_PKEY_generate(ctx,&key)>0);
        cert = X509_new();
        CHECK(cert && X509_set_version(cert,2));
        CHECK(ASN1_INTEGER_set(X509_get_serialNumber(cert),1));
        CHECK(X509_gmtime_adj(X509_getm_notBefore(cert),0));
        CHECK(X509_gmtime_adj(X509_getm_notAfter(cert),2592000));
        X509_NAME *name = X509_get_subject_name(cert);
        CHECK(X509_NAME_add_entry_by_txt(name,"CN",MBSTRING_ASC,
                                         (const unsigned char *)"Lab",-1,-1,0));
        CHECK(X509_set_issuer_name(cert,name) && X509_set_pubkey(cert,key));
        CHECK(X509_sign(cert,key,NULL)>0);
        BIO *pub = BIO_new_file("cert","wb");
        CHECK(pub && i2d_X509_bio(pub,cert) && BIO_free(pub));
        if (getenv("LAB_NOATTR")) flags |= CMS_NOATTR;
        cms = CMS_sign(NULL,NULL,NULL,NULL,flags|CMS_PARTIAL);
        CHECK(cms && CMS_add1_signer(cms,cert,key,EVP_sha512(),flags));
        CHECK(CMS_final(cms,data,NULL,flags));
        BIO *out = BIO_new_fp(stdout,BIO_NOCLOSE);
        CHECK(out && i2d_CMS_bio(out,cms) && BIO_flush(out));
        EVP_PKEY_free(key);
        EVP_PKEY_CTX_free(ctx);
        BIO_free(out);
    } else {
        BIO *in = BIO_new_file("wire","rb");
        BIO *pub = BIO_new_file("cert","rb");
        CHECK(in && pub);
        cms = d2i_CMS_bio(in,NULL);
        cert = d2i_X509_bio(pub,NULL);
        CHECK(cms && cert && CMS_is_detached(cms));
        CHECK(X509_verify(cert,X509_get0_pubkey(cert))==1);
        STACK_OF(X509) *pins = sk_X509_new_null();
        CHECK(pins && sk_X509_push(pins,cert));
        CHECK(CMS_verify(cms,pins,NULL,data,NULL,flags|CMS_NOINTERN|CMS_NO_SIGNER_CERT_VERIFY));
        sk_X509_free(pins);
        BIO_free(pub);
        BIO_free(in);
    }
    CMS_ContentInfo_free(cms);
    X509_free(cert);
    BIO_free(data);
    return exports;
}
